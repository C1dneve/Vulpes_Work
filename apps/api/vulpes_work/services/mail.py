from __future__ import annotations

from email.message import EmailMessage
import smtplib
import ssl
from typing import Protocol

from vulpes_work.core.config import Settings, get_settings


class Mailer(Protocol):
    def send(self, recipient: str, subject: str, body: str, html_body: str | None = None) -> None: ...


class DisabledMailer:
    """Default fail-closed adapter: no SMTP traffic is emitted."""

    def send(self, recipient: str, subject: str, body: str, html_body: str | None = None) -> None:
        raise RuntimeError("Envio de e-mail está desabilitado; configure SMTP próprio")


class SMTPMailer:
    """Synchronous SMTP adapter for an operator-managed mail server."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if not self.settings.smtp_enabled:
            raise RuntimeError("SMTP_ENABLED não está habilitado")
        if not self.settings.smtp_host or not self.settings.smtp_from:
            raise RuntimeError("SMTP_HOST e SMTP_FROM são obrigatórios")

    def send(self, recipient: str, subject: str, body: str, html_body: str | None = None) -> None:
        message = EmailMessage()
        message["From"] = self.settings.smtp_from
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)
        if html_body:
            message.add_alternative(html_body, subtype="html")
        context = ssl.create_default_context()
        security = self.settings.smtp_security
        if security == "ssl":
            client = smtplib.SMTP_SSL(
                self.settings.smtp_host, self.settings.smtp_port,
                timeout=self.settings.smtp_timeout_seconds, context=context,
            )
        else:
            client = smtplib.SMTP(
                self.settings.smtp_host, self.settings.smtp_port,
                timeout=self.settings.smtp_timeout_seconds,
            )
        with client as smtp:
            if security == "starttls":
                smtp.starttls(context=context)
            if self.settings.smtp_username:
                smtp.login(self.settings.smtp_username, self.settings.smtp_password or "")
            smtp.send_message(message)


class FakeMailer:
    """In-memory mail adapter for tests; the three-field tuple stays backwards compatible."""

    def __init__(self) -> None:
        self.messages: list[tuple[str, str, str]] = []
        self.html_messages: list[str | None] = []

    def send(self, recipient: str, subject: str, body: str, html_body: str | None = None) -> None:
        self.messages.append((recipient, subject, body))
        self.html_messages.append(html_body)


def build_mailer(settings: Settings | None = None) -> Mailer:
    """Return the configured SMTP adapter or an explicit disabled adapter."""
    resolved = settings or get_settings()
    return SMTPMailer(resolved) if resolved.smtp_enabled else DisabledMailer()
