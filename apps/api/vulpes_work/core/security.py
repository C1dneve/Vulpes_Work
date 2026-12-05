from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from sqlalchemy import select
from sqlalchemy.orm import Session

from vulpes_work.core.config import get_settings
from vulpes_work.modules.identity.models import User, UserSession


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session, user: User) -> tuple[str, datetime]:
    settings = get_settings()
    token = secrets.token_urlsafe(48)
    expires = datetime.now(timezone.utc) + timedelta(seconds=settings.session_ttl_seconds)
    db.add(UserSession(user_id=user.id, token_hash=token_hash(token), expires_at=expires))
    return token, expires


def authenticate_token(db: Session, token: str) -> User | None:
    record = db.scalar(select(UserSession).where(UserSession.token_hash == token_hash(token), UserSession.revoked_at.is_(None)))
    if record is None:
        return None
    expires = record.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc):
        return None
    user = db.get(User, record.user_id)
    return user if user and user.is_active else None


def constant_time_secret_matches(expected: str | None, supplied: str) -> bool:
    return bool(expected) and hmac.compare_digest(expected.encode(), supplied.encode())


class CredentialCipher:
    """Fernet envelope encryption with an external, rotatable key ring.

    `VULPES_CREDENTIAL_KEYS` is an ordered comma-separated key ring: the first
    key encrypts new values and all keys can decrypt during a rotation window.
    The legacy single-key variable is accepted for local compatibility.
    """

    def __init__(self, key: str | None = None) -> None:
        import os
        raw = key or os.getenv("VULPES_CREDENTIAL_KEYS") or os.getenv("VULPES_CREDENTIAL_KEY")
        self._keys = [item.strip() for item in (raw or "").split(",") if item.strip()]
        if not self._keys:
            raise ValueError("VULPES_CREDENTIAL_KEYS não configurada")
        self._fernets = [Fernet(item.encode()) for item in self._keys]
        self._multi = MultiFernet(self._fernets)

    def encrypt(self, plaintext: str) -> bytes:
        return self._fernets[0].encrypt(plaintext.encode("utf-8"))

    def decrypt(self, ciphertext: bytes) -> str:
        try:
            return self._multi.decrypt(ciphertext).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Credencial não pôde ser descriptografada") from exc

    def rotate(self, ciphertext: bytes) -> bytes:
        if len(self._fernets) < 2:
            raise ValueError("Rotação exige chave nova primeiro e chave antiga em seguida")
        try:
            return self._multi.rotate(ciphertext)
        except InvalidToken as exc:
            raise ValueError("Credencial não pôde ser rotacionada com o keyring atual") from exc
