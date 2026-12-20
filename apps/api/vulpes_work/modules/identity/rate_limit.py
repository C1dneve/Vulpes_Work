"""Persistent HMAC-keyed rate limiting shared by API processes."""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import case, delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.modules.identity.models import IdentityRateLimitCounter


@dataclass(frozen=True, slots=True)
class RateLimitResult:
    count: int
    allowed: bool
    retry_after: int


class PersistentRateLimiter:
    """Atomic fixed-window counters stored in PostgreSQL (SQLite for unit tests)."""

    def __init__(self, session: Session) -> None:
        self.session = session
        configured_secret = get_settings().identity_rate_limit_secret
        if not configured_secret:
            raise PlatformError(
                "rate_limit_unavailable",
                "Segredo de rate limiting não configurado para este processo",
                503,
            )
        self._secret = configured_secret.encode("utf-8")

    def digest(self, scope: str, subject: str) -> str:
        message = f"{scope}\0{subject}".encode("utf-8")
        return hmac.new(self._secret, message, hashlib.sha256).hexdigest()

    def _now(self) -> datetime:
        # PostgreSQL is the shared clock across API processes. SQLite uses the
        # application clock only in unit tests; production settings forbid it.
        if self.session.get_bind().dialect.name == "postgresql":
            value = self.session.scalar(select(func.current_timestamp()))
            if value is not None:
                return value if value.tzinfo is not None else value.replace(tzinfo=utcnow().tzinfo)
        return utcnow()

    def count(self, scope: str, subject: str, window_seconds: int) -> int:
        try:
            now = self._now()
            digest = self.digest(scope, subject)
            cutoff = now - timedelta(seconds=window_seconds)
            statement = select(IdentityRateLimitCounter.count).where(
                IdentityRateLimitCounter.scope == scope,
                IdentityRateLimitCounter.key_digest == digest,
                IdentityRateLimitCounter.window_started_at > cutoff,
                IdentityRateLimitCounter.expires_at > now,
            )
            return int(self.session.scalar(statement) or 0)
        except SQLAlchemyError as exc:
            self.session.rollback()
            raise PlatformError(
                "rate_limit_unavailable",
                "Não foi possível validar o limite de tentativas; tente novamente",
                503,
            ) from exc

    def consume(self, scope: str, subject: str, limit: int, window_seconds: int) -> RateLimitResult:
        if limit < 1 or window_seconds < 1:
            raise ValueError("Rate limit deve ter limite e janela positivos")
        try:
            # Keep clock acquisition and dialect lookup inside the fail-closed
            # boundary too: a database outage must become 503, never bypass a
            # rate-limit check or leak as an unhandled server error.
            now = self._now()
            digest = self.digest(scope, subject)
            cutoff = now - timedelta(seconds=window_seconds)
            table = IdentityRateLimitCounter.__table__
            dialect = self.session.get_bind().dialect.name
            insert = (
                pg_insert(table) if dialect == "postgresql"
                else sqlite_insert(table) if dialect == "sqlite"
                else None
            )
            if insert is None:
                raise PlatformError(
                    "rate_limit_unavailable",
                    "Armazenamento de rate limit indisponível",
                    503,
                )

            reset_window = table.c.window_started_at <= cutoff
            statement = insert.values(
                scope=scope,
                key_digest=digest,
                window_started_at=now,
                count=1,
                expires_at=now + timedelta(seconds=window_seconds),
                updated_at=now,
            ).on_conflict_do_update(
                index_elements=[table.c.scope, table.c.key_digest],
                set_={
                    "window_started_at": case((reset_window, now), else_=table.c.window_started_at),
                    "count": case((reset_window, 1), else_=table.c.count + 1),
                    "expires_at": case(
                        (reset_window, now + timedelta(seconds=window_seconds)),
                        else_=table.c.expires_at,
                    ),
                    "updated_at": now,
                },
            ).returning(table.c.count, table.c.expires_at)
            row = self.session.execute(statement).one()
            count = int(row.count)
            expires_at = row.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=now.tzinfo)
            retry_after = max(1, int((expires_at - now).total_seconds()))
            # The expiry index makes this cleanup bounded by expired rows and
            # deterministic. It runs in the same short transaction as the upsert.
            self.session.execute(delete(IdentityRateLimitCounter).where(
                IdentityRateLimitCounter.expires_at <= now,
            ))
            self.session.flush()
            # Persist each attempt independently from the business transaction.
            # In particular, a 429 response must not roll back its counter when
            # FastAPI closes the request-scoped session after the exception.
            self.session.commit()
            return RateLimitResult(count=count, allowed=count <= limit, retry_after=retry_after)
        except SQLAlchemyError as exc:
            self.session.rollback()
            raise PlatformError(
                "rate_limit_unavailable",
                "Não foi possível validar o limite de tentativas; tente novamente",
                503,
            ) from exc

    def clear(self, scope: str, subject: str) -> None:
        try:
            self.session.execute(delete(IdentityRateLimitCounter).where(
                IdentityRateLimitCounter.scope == scope,
                IdentityRateLimitCounter.key_digest == self.digest(scope, subject),
            ))
        except SQLAlchemyError as exc:
            self.session.rollback()
            raise PlatformError(
                "rate_limit_unavailable",
                "Não foi possível atualizar o limite de tentativas; tente novamente",
                503,
            ) from exc

    @staticmethod
    def reject_if_limited(result: RateLimitResult) -> None:
        if not result.allowed:
            raise PlatformError(
                "rate_limited",
                "Muitas tentativas. Aguarde antes de tentar novamente.",
                429,
                headers={"Retry-After": str(result.retry_after)},
            )
