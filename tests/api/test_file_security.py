from __future__ import annotations

import os
import socket
import struct
import threading
from io import BytesIO

import pytest
from PIL import Image
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, TextStringObject

from vulpes_work.services.file_security import (
    FileRejected, ScannerUnavailable, clamav_scan_file, promote_clean, resolve_storage_path,
    validate_upload, write_quarantine,
)


def test_allowlist_accepts_utf8_text_and_valid_png():
    text = validate_upload("notes.md", "text/markdown", b"# Evidencia\nTexto seguro", 20 * 1024 * 1024)
    assert text.mime_type == "text/markdown" and text.extension == ".md"
    assert len(text.sha256) == 64

    image = Image.new("RGB", (2, 2), (20, 60, 120))
    stream = BytesIO()
    image.save(stream, format="PNG")
    png = validate_upload("diagram.png", "image/png", stream.getvalue(), 20 * 1024 * 1024)
    assert png.mime_type == "image/png"


def test_jpeg_upload_is_reencoded_without_exif_metadata():
    image = Image.new("RGB", (3, 3), (120, 40, 10))
    stream = BytesIO()
    exif = Image.Exif()
    exif[0x010E] = "private location metadata"  # ImageDescription
    image.save(stream, format="JPEG", exif=exif)
    original = stream.getvalue()
    validated = validate_upload("photo.jpg", "image/jpeg", original, 20 * 1024 * 1024)
    assert validated.content.startswith(b"\xff\xd8\xff")
    with Image.open(BytesIO(validated.content)) as cleaned:
        assert cleaned.getexif().get(0x010E) is None
    assert validated.sha256 != __import__("hashlib").sha256(original).hexdigest()


def test_allowlist_rejects_svg_binary_text_and_mime_mismatch():
    with pytest.raises(FileRejected, match="Formato não permitido"):
        validate_upload("active.svg", "image/svg+xml", b"<svg/>", 1024)
    with pytest.raises(FileRejected, match="bytes nulos"):
        validate_upload("bad.txt", "text/plain", b"hello\x00world", 1024)
    with pytest.raises(FileRejected, match="MIME"):
        validate_upload("notes.txt", "application/pdf", b"hello", 1024)


def test_pdf_with_javascript_action_is_rejected():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer._root_object[NameObject("/OpenAction")] = DictionaryObject({
        NameObject("/S"): NameObject("/JavaScript"),
        NameObject("/JS"): TextStringObject("app.alert('unsafe')"),
    })
    data = BytesIO()
    writer.write(data)
    with pytest.raises(FileRejected, match="ação ativa"):
        validate_upload("unsafe.pdf", "application/pdf", data.getvalue(), 1024 * 1024)


def test_storage_path_is_tenant_scoped_and_clamav_instream_protocol(tmp_path, monkeypatch):
    key = "quarantine/00000000-0000-0000-0000-000000000001/00000000-0000-0000-0000-000000000002.txt"
    path = write_quarantine(str(tmp_path), key, b"safe content")
    assert path.read_bytes() == b"safe content"
    assert resolve_storage_path(str(tmp_path), key) == path
    if os.name == "posix":
        # The production containers run Linux; keep the private POSIX mode
        # contract strict there. Windows stat() reports ACL-backed files with
        # synthetic mode bits, so these assertions are not portable to NTFS.
        assert path.stat().st_mode & 0o777 == 0o600
        assert path.parent.stat().st_mode & 0o777 == 0o700
        assert path.parent.parent.stat().st_mode & 0o777 == 0o700
    else:
        assert path.is_file()
        assert path.parent.is_dir()
        assert path.parent.parent.is_dir()
    with pytest.raises(ValueError):
        resolve_storage_path(str(tmp_path), "../escape.txt")

    class FakeSocket:
        def __init__(self):
            self.sent = bytearray()
            self.replied = False
        def settimeout(self, _timeout):
            pass
        def sendall(self, data):
            self.sent.extend(data)
        def recv(self, _size):
            if self.replied:
                return b""
            self.replied = True
            return b"stream: OK\0"
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False

    fake = FakeSocket()
    monkeypatch.setattr(socket, "create_connection", lambda *_args, **_kwargs: fake)
    from datetime import datetime, timedelta, timezone
    import vulpes_work.services.file_security as file_security
    monkeypatch.setattr(file_security, "clamav_database_updated_at",
                        lambda *_args, **_kwargs: datetime.now(timezone.utc) - timedelta(hours=1))
    assert clamav_scan_file(path, host="fake", port=3310, timeout=1) == "clean"
    assert fake.sent.startswith(b"zINSTREAM\0")
    assert struct.pack("!I", len(b"safe content")) in fake.sent
    assert fake.sent.endswith(struct.pack("!I", 0))
    clean_key = promote_clean(str(tmp_path), key)
    clean_path = resolve_storage_path(str(tmp_path), clean_key)
    assert clean_key.startswith("clean/") and clean_path.read_bytes() == b"safe content"
    assert not path.exists()
    assert promote_clean(str(tmp_path), key) == clean_key  # crash-recovery idempotency


def test_clamav_refuses_signature_database_older_than_24_hours(tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone
    import vulpes_work.services.file_security as file_security

    path = tmp_path / "sample.txt"
    path.write_text("safe", encoding="utf-8")
    monkeypatch.setattr(file_security, "clamav_database_updated_at",
                        lambda *_args, **_kwargs: datetime.now(timezone.utc) - timedelta(hours=25))
    with pytest.raises(ScannerUnavailable, match="mais de 24 horas"):
        clamav_scan_file(path, host="fake", port=3310, timeout=1)


def test_clamav_version_response_exposes_signature_timestamp(monkeypatch):
    from datetime import datetime, timezone
    import vulpes_work.services.file_security as file_security

    class FakeVersionSocket:
        def __init__(self):
            self.sent = b""
        def settimeout(self, _timeout):
            pass
        def sendall(self, data):
            self.sent += data
        def recv(self, _size):
            return b"ClamAV 1.4.2/28000/Thu Dec  3 12:00:00 2026\0"
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False

    fake = FakeVersionSocket()
    monkeypatch.setattr(socket, "create_connection", lambda *_args, **_kwargs: fake)
    parsed = file_security.clamav_database_updated_at("fake", 3310, 1)
    assert fake.sent == b"zVERSION\0"
    assert parsed == datetime(2026, 12, 3, 12, 0, 0, tzinfo=timezone.utc)


def test_clamav_version_response_without_database_date_fails_closed(monkeypatch):
    import vulpes_work.services.file_security as file_security

    class FakeVersionSocket:
        def settimeout(self, _timeout):
            pass
        def sendall(self, _data):
            pass
        def recv(self, _size):
            return b"ClamAV 1.4.2/28000\0"
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False

    monkeypatch.setattr(socket, "create_connection", lambda *_args, **_kwargs: FakeVersionSocket())
    with pytest.raises(ScannerUnavailable, match="data de base reconhecível"):
        file_security.clamav_database_updated_at("fake", 3310, 1)


def test_clamav_refuses_signature_database_timestamp_too_far_in_future(tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone
    import vulpes_work.services.file_security as file_security

    path = tmp_path / "sample.txt"
    path.write_text("safe", encoding="utf-8")
    monkeypatch.setattr(file_security, "clamav_database_updated_at",
                        lambda *_args, **_kwargs: datetime.now(timezone.utc) + timedelta(minutes=10))
    with pytest.raises(ScannerUnavailable, match="futura"):
        clamav_scan_file(path, host="fake", port=3310, timeout=1)
