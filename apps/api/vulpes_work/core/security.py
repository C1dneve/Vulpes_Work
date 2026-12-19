from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from sqlalchemy import select
from sqlalchemy.orm import Session

from vulpes_work.core.config import get_settings
from vulpes_work.modules.identity.models import IdentitySecurityEvent, User, UserSession


IDLE_TTL = timedelta(hours=12)
ABSOLUTE_TTL = timedelta(days=7)
SESSION_RENEWAL_INTERVAL = timedelta(minutes=5)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session, user: User) -> tuple[str, str, datetime]:
    """Create an opaque server-side session and a separate CSRF synchronizer token.

    Only the hashes are persisted. The raw values are returned once to the HTTP
    layer; the session token is written only to an HttpOnly cookie and the CSRF
    token is available through GET /auth/csrf.
    """
    now = datetime.now(timezone.utc)
    session_token = secrets.token_urlsafe(48)
    csrf_token = secrets.token_urlsafe(32)
    absolute_expires_at = now + ABSOLUTE_TTL
    expires_at = min(now + IDLE_TTL, absolute_expires_at)
    db.add(UserSession(
        user_id=user.id,
        token_hash=token_hash(session_token),
        csrf_token_hash=token_hash(csrf_token),
        expires_at=expires_at,
        absolute_expires_at=absolute_expires_at,
        last_activity_at=now,
    ))
    db.add(IdentitySecurityEvent(
        user_id=user.id,
        event_type="session.created",
        metadata_json={},
    ))
    return session_token, csrf_token, expires_at


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def resolve_session(
    db: Session,
    token: str,
    *,
    now: datetime | None = None,
    renew: bool = True,
) -> tuple[User, UserSession, bool] | None:
    """Resolve, validate and conditionally renew a cookie session.

    A renewal is committed before tenant context is established. This matters on
    PostgreSQL because transaction-local app.user_id/app.tenant_id settings must
    remain active for the protected handler's RLS queries.
    """
    if not token or len(token) > 256:
        return None
    current = _aware(now) if now is not None else datetime.now(timezone.utc)
    record = db.scalar(
        select(UserSession)
        .where(UserSession.token_hash == token_hash(token))
        .with_for_update()
    )
    if record is None or record.revoked_at is not None:
        return None

    idle_expiry = _aware(record.expires_at)
    absolute_expiry = _aware(record.absolute_expires_at)
    if current >= idle_expiry or current >= absolute_expiry:
        record.revoked_at = current
        db.commit()
        return None

    user = db.get(User, record.user_id)
    if user is None or not user.is_active:
        record.revoked_at = current
        db.commit()
        return None

    renewed = renew_session(db, record, now=current) if renew else False
    return user, record, renewed


def renew_session(db: Session, record: UserSession, *, now: datetime | None = None) -> bool:
    """Renew an already validated session after request-level CSRF checks."""
    current = _aware(now) if now is not None else datetime.now(timezone.utc)
    absolute_expiry = _aware(record.absolute_expires_at)
    last_activity = _aware(record.last_activity_at)
    if current - last_activity < SESSION_RENEWAL_INTERVAL:
        return False
    if record.revoked_at is not None or current >= absolute_expiry or current >= _aware(record.expires_at):
        return False
    record.last_activity_at = current
    record.expires_at = min(current + IDLE_TTL, absolute_expiry)
    db.commit()
    return True


def authenticate_token(db: Session, token: str) -> User | None:
    """Legacy non-browser token resolver, enabled only by explicit test/dev config."""
    resolved = resolve_session(db, token, renew=False)
    return resolved[0] if resolved else None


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
