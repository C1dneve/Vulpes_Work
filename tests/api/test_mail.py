from __future__ import annotations

from dataclasses import replace
from unittest.mock import MagicMock, patch

import pytest

from vulpes_work.core.config import get_settings
from vulpes_work.services.mail import DisabledMailer, SMTPMailer


def _smtp_settings(security: str = "starttls"):
    return replace(
        get_settings(), smtp_enabled=True, smtp_host="mail.internal.test",
        smtp_port=587, smtp_username="vulpes", smtp_password="secret",
        smtp_from="noreply@example.test", smtp_security=security,
        smtp_timeout_seconds=9,
    )


def test_disabled_mailer_never_sends():
    with pytest.raises(RuntimeError, match="desabilitado"):
        DisabledMailer().send("user@example.test", "Subject", "Body")


@pytest.mark.parametrize("security", ["starttls", "ssl", "none"])
def test_smtp_mailer_uses_configured_transport(security: str):
    settings = _smtp_settings(security)
    smtp = MagicMock()
    factory = "smtplib.SMTP_SSL" if security == "ssl" else "smtplib.SMTP"
    with patch(factory, return_value=smtp) as create_client:
        SMTPMailer(settings).send("user@example.test", "Hello", "Test body")
    create_client.assert_called_once()
    smtp.__enter__.return_value.login.assert_called_once_with("vulpes", "secret")
    smtp.__enter__.return_value.send_message.assert_called_once()
    if security == "starttls":
        smtp.__enter__.return_value.starttls.assert_called_once()
    else:
        smtp.__enter__.return_value.starttls.assert_not_called()


def test_smtp_mailer_requires_enabled_configuration():
    with pytest.raises(RuntimeError, match="SMTP_ENABLED"):
        SMTPMailer(replace(get_settings(), smtp_enabled=False))


def test_smtp_mailer_adds_html_alternative():
    settings = _smtp_settings("none")
    smtp = MagicMock()
    with patch("smtplib.SMTP", return_value=smtp):
        SMTPMailer(settings).send(
            "user@example.test", "Verify", "Plain text link",
            "<html><body><a href='https://example.test/verify'>Verify</a></body></html>",
        )
    message = smtp.__enter__.return_value.send_message.call_args.args[0]
    assert message.get_content_type() == "multipart/alternative"
    parts = list(message.iter_parts())
    assert [part.get_content_type() for part in parts] == ["text/plain", "text/html"]
    assert "Plain text link" in parts[0].get_content()
    assert "https://example.test/verify" in parts[1].get_content()


def test_production_rejects_plaintext_smtp(monkeypatch):
    monkeypatch.setenv("VULPES_ENV", "production")
    monkeypatch.setenv("VULPES_SECRET_KEY", "production-secret-key-with-at-least-32-bytes")
    monkeypatch.setenv("IDENTITY_RATE_LIMIT_SECRET", "different-rate-limit-secret-with-32-bytes")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@localhost/vulpes")
    monkeypatch.setenv("PUBLIC_WEB_URL", "https://vulpes.example.test")
    monkeypatch.setenv("SMTP_ENABLED", "true")
    monkeypatch.setenv("SMTP_HOST", "mailpit")
    monkeypatch.setenv("SMTP_FROM", "noreply@vulpes.example.test")
    monkeypatch.setenv("SMTP_SECURITY", "none")
    get_settings.cache_clear()
    try:
        with pytest.raises(ValueError, match="Produção exige SMTP_SECURITY"):
            get_settings()
    finally:
        get_settings.cache_clear()
