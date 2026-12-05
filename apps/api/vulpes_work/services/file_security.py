from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
import os
import re
import socket
import struct
import unicodedata
import uuid
from typing import BinaryIO

from PIL import Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader


@dataclass(frozen=True, slots=True)
class ValidatedUpload:
    filename: str
    extension: str
    mime_type: str
    size_bytes: int
    sha256: str
    content: bytes


class FileRejected(ValueError):
    """The upload violates the approved evidence allowlist or file safety rules."""


class ScannerUnavailable(RuntimeError):
    """ClamAV could not provide a trustworthy verdict; the file must remain quarantined."""


class MalwareDetected(RuntimeError):
    """ClamAV positively identified malware in the submitted file."""


ALLOWED_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".txt": "text/plain",
    ".md": "text/markdown",
}
MAX_TEXT_CONTROL_RATIO = 0.02
PDF_ACTIVE_KEYS = {
    "/JavaScript", "/JS", "/EmbeddedFiles", "/OpenAction", "/AA", "/Launch",
    "/RichMedia", "/XFA", "/SubmitForm", "/ImportData", "/GoToE",
}


def _safe_filename(raw: str | None) -> tuple[str, str]:
    if not raw:
        raise FileRejected("Nome do arquivo ausente")
    normalized = unicodedata.normalize("NFC", raw.replace("\\", "/").split("/")[-1]).strip()
    if not normalized or normalized in {".", ".."} or any(ord(ch) < 32 for ch in normalized):
        raise FileRejected("Nome do arquivo inválido")
    if len(normalized.encode("utf-8")) > 255:
        raise FileRejected("Nome do arquivo excede 255 bytes")
    suffix = Path(normalized).suffix.lower()
    if suffix not in ALLOWED_TYPES:
        raise FileRejected("Formato não permitido. Use PDF, PNG, JPG/JPEG, TXT ou Markdown")
    return normalized, suffix


def _reject_pdf_active_content(data: bytes) -> None:
    try:
        reader = PdfReader(__import__("io").BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise FileRejected("PDFs criptografados não são aceitos")
        root = reader.trailer.get("/Root")
        seen: set[int] = set()

        def visit(obj: object, depth: int = 0) -> bool:
            if depth > 20 or obj is None:
                return False
            try:
                if hasattr(obj, "get_object"):
                    obj = obj.get_object()  # type: ignore[union-attr]
            except Exception:
                return True  # An object that cannot be resolved is not trusted.
            oid = id(obj)
            if oid in seen:
                return False
            seen.add(oid)
            if isinstance(obj, dict):
                if any(str(key) in PDF_ACTIVE_KEYS for key in obj.keys()):
                    return True
                return any(visit(value, depth + 1) for value in obj.values())
            if isinstance(obj, (list, tuple)):
                return any(visit(value, depth + 1) for value in obj)
            return False

        if visit(root):
            raise FileRejected("PDF contém ação ativa, JavaScript ou anexo incorporado")
        for page in reader.pages:
            if visit(page.get("/Annots")):
                raise FileRejected("PDF contém anotação ou ação ativa não permitida")
    except FileRejected:
        raise
    except Exception as exc:
        raise FileRejected("PDF inválido ou não pôde ser inspecionado com segurança") from exc


def _normalize_image(data: bytes, extension: str) -> bytes:
    """Decode/re-encode images so EXIF/IPTC/XMP metadata is not persisted."""
    try:
        with Image.open(BytesIO(data)) as image:
            if image.width * image.height > 40_000_000:
                raise FileRejected("Imagem com dimensões excessivas")
            image.load()
            image = ImageOps.exif_transpose(image)
            output = BytesIO()
            if extension == ".png":
                mode = "RGBA" if "A" in image.getbands() else "RGB"
                image.convert(mode).save(output, format="PNG", optimize=True)
            else:
                image.convert("RGB").save(output, format="JPEG", quality=90, optimize=True, progressive=False)
            return output.getvalue()
    except FileRejected:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise FileRejected("Imagem inválida ou não pôde ser reprocessada com segurança") from exc


def validate_upload(filename: str | None, content_type: str | None, data: bytes, max_bytes: int) -> ValidatedUpload:
    safe_name, extension = _safe_filename(filename)
    if not data:
        raise FileRejected("Arquivo vazio não é permitido")
    if len(data) > max_bytes:
        raise FileRejected("Limite por arquivo é 20 MB")

    expected_mime = ALLOWED_TYPES[extension]
    declared = (content_type or "").split(";", 1)[0].strip().lower()
    compatible = {expected_mime, "application/octet-stream"}
    if extension in {".txt", ".md"}:
        compatible.update({"text/plain", "text/markdown"})
    if declared and declared not in compatible:
        raise FileRejected("Tipo MIME informado não corresponde ao formato permitido")

    stored_data = data
    if extension == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise FileRejected("Conteúdo não corresponde a um PDF")
        _reject_pdf_active_content(data)
    elif extension == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise FileRejected("Conteúdo não corresponde a um PNG")
        stored_data = _normalize_image(data, extension)
    elif extension in {".jpg", ".jpeg"}:
        if not data.startswith(b"\xff\xd8\xff"):
            raise FileRejected("Conteúdo não corresponde a um JPEG")
        stored_data = _normalize_image(data, extension)
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise FileRejected("TXT e Markdown devem usar UTF-8") from exc
        if "\x00" in text:
            raise FileRejected("Texto com bytes nulos não é permitido")
        controls = sum(1 for ch in text if ord(ch) < 32 and ch not in "\t\n\r")
        if text and controls / len(text) > MAX_TEXT_CONTROL_RATIO:
            raise FileRejected("Arquivo contém controles binários e não é texto simples")

    if len(stored_data) > max_bytes:
        raise FileRejected("Arquivo excede 20 MB após normalização segura")
    return ValidatedUpload(safe_name, extension, expected_mime, len(stored_data), sha256(stored_data).hexdigest(), stored_data)


def quarantine_storage_key(tenant_id: str, evidence_id: str, extension: str) -> str:
    return f"quarantine/{tenant_id}/{evidence_id}{extension}"


def _validate_storage_key(storage_key: str) -> tuple[str, str, str]:
    key = PurePosixPath(storage_key)
    if len(key.parts) != 3 or key.parts[0] not in {"quarantine", "clean"}:
        raise ValueError("Invalid storage key")
    area, tenant_part, filename = key.parts
    if any(part in {"", ".", ".."} for part in key.parts):
        raise ValueError("Invalid storage key")
    try:
        uuid.UUID(tenant_part)
        uuid.UUID(Path(filename).stem)
    except ValueError as exc:
        raise ValueError("Invalid storage identity") from exc
    if Path(filename).suffix.lower() not in ALLOWED_TYPES:
        raise ValueError("Storage key extension is not allowed")
    return area, tenant_part, filename


def resolve_storage_path(root: str, storage_key: str) -> Path:
    key = _validate_storage_key(storage_key)
    root_path = Path(root).resolve()
    target = (root_path / Path(*key)).resolve()
    if root_path not in target.parents:
        raise ValueError("Storage key escapes upload root")
    return target


def _ensure_private_storage_directories(root: str, target: Path) -> None:
    root_path = Path(root).resolve()
    area_path = target.parent.parent
    tenant_path = target.parent
    for directory in (root_path, area_path, tenant_path):
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        directory.chmod(0o700)


def write_quarantine(root: str, storage_key: str, data: bytes) -> Path:
    area, _tenant, _filename = _validate_storage_key(storage_key)
    if area != "quarantine":
        raise ValueError("New uploads can only be written to quarantine")
    target = resolve_storage_path(root, storage_key)
    _ensure_private_storage_directories(root, target)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    fd = os.open(target, flags, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        try:
            target.unlink(missing_ok=True)
        finally:
            raise
    return target


def promote_clean(root: str, quarantine_key: str) -> str:
    """Atomically move a clean scan result from quarantine to private clean storage."""
    area, tenant_part, filename = _validate_storage_key(quarantine_key)
    if area != "quarantine":
        raise ValueError("Only quarantined files can be promoted")
    source = resolve_storage_path(root, quarantine_key)
    clean_key = f"clean/{tenant_part}/{filename}"
    target = resolve_storage_path(root, clean_key)
    _ensure_private_storage_directories(root, target)
    if not source.exists() and target.is_file():
        # Idempotent recovery if the worker died after os.replace but before DB commit.
        return clean_key
    if not source.is_file():
        raise FileNotFoundError("Quarantined evidence file was not found")
    os.replace(source, target)
    return clean_key


def delete_storage_file(root: str, storage_key: str | None) -> bool:
    if not storage_key:
        return True
    try:
        target = resolve_storage_path(root, storage_key)
        target.unlink(missing_ok=True)
        return True
    except (ValueError, OSError):
        # Never attempt to remove a path outside the private upload root.
        return False


MAX_SIGNATURE_AGE = timedelta(hours=24)


def clamav_database_updated_at(host: str = "clamav", port: int = 3310, timeout: float = 30.0) -> datetime:
    """Read the loaded signature timestamp from clamd's VERSION response."""
    try:
        with socket.create_connection((host, port), timeout=timeout) as client:
            client.settimeout(timeout)
            client.sendall(b"zVERSION\0")
            response = bytearray()
            while len(response) < 4096:
                block = client.recv(1024)
                if not block:
                    break
                response.extend(block)
                if b"\0" in block or b"\n" in block:
                    break
    except (OSError, TimeoutError) as exc:
        raise ScannerUnavailable("Não foi possível consultar a versão/base do ClamAV") from exc

    version_text = bytes(response).replace(b"\0", b"").decode("utf-8", "replace").strip()
    match = re.search(r"/\d+/([A-Za-z]{3} [A-Za-z]{3}\s+\d{1,2} \d{2}:\d{2}:\d{2} \d{4})$", version_text)
    if not match:
        raise ScannerUnavailable("ClamAV não informou uma data de base reconhecível")
    try:
        stamp = datetime.strptime(match.group(1), "%a %b %d %H:%M:%S %Y")
    except ValueError as exc:
        raise ScannerUnavailable("Data da base de assinaturas do ClamAV inválida") from exc
    # The clamd container is explicitly configured with TZ=UTC in Compose.
    return stamp.replace(tzinfo=timezone.utc)


def clamav_scan_file(path: Path, host: str = "clamav", port: int = 3310, timeout: float = 30.0) -> str:
    """Scan a quarantined file using clamd's framed INSTREAM protocol.

    Signature freshness is checked before scanning. ClamAV's TCP command socket is
    deliberately only reachable inside the private Compose network; it has no
    transport encryption or authentication of its own.
    """
    updated_at = clamav_database_updated_at(host, port, timeout)
    age = datetime.now(timezone.utc) - updated_at
    if age < timedelta(minutes=-5) or age > MAX_SIGNATURE_AGE:
        raise ScannerUnavailable("Base de assinaturas ClamAV ausente, futura ou com mais de 24 horas")
    try:
        with socket.create_connection((host, port), timeout=timeout) as client:
            client.settimeout(timeout)
            client.sendall(b"zINSTREAM\0")
            with path.open("rb") as stream:
                while chunk := stream.read(64 * 1024):
                    client.sendall(struct.pack("!I", len(chunk)))
                    client.sendall(chunk)
            client.sendall(struct.pack("!I", 0))
            response = bytearray()
            while len(response) < 4096:
                block = client.recv(1024)
                if not block:
                    break
                response.extend(block)
                if b"\0" in block or b"\n" in block:
                    break
    except (OSError, TimeoutError) as exc:
        raise ScannerUnavailable("ClamAV indisponível ou sem resposta") from exc

    verdict = bytes(response).replace(b"\0", b"").decode("utf-8", "replace").strip()
    if verdict.endswith(": OK") or verdict == "OK":
        return "clean"
    if verdict.endswith(" FOUND"):
        return "infected"
    raise ScannerUnavailable("ClamAV não forneceu um veredito confiável")
