from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal


@dataclass(frozen=True, slots=True)
class Settings:
    app_env: Literal["development", "test", "production"]
    database_url: str
    migration_database_url: str | None
    secret_key: str
    bootstrap_token: str | None
    cors_origins: tuple[str, ...]
    api_prefix: str
    session_ttl_seconds: int
    upload_root: str
    max_file_bytes: int
    max_assignment_bytes: int
    clamav_host: str
    clamav_port: int
    clamav_timeout_seconds: float
    fake_integrations: bool
    worker_poll_seconds: float
    smtp_enabled: bool
    smtp_host: str | None
    smtp_port: int
    smtp_username: str | None
    smtp_password: str | None
    smtp_from: str | None
    smtp_security: Literal["starttls", "ssl", "none"]
    smtp_timeout_seconds: float

    @property
    def production(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    env = os.getenv("VULPES_ENV", "development").strip().lower()
    if env not in {"development", "test", "production"}:
        raise ValueError("VULPES_ENV deve ser development, test ou production")
    secret = os.getenv("VULPES_SECRET_KEY", "development-only-change-this-secret-key")
    if len(secret.encode("utf-8")) < 32:
        raise ValueError("VULPES_SECRET_KEY deve ter pelo menos 32 bytes")
    if env == "production":
        if "VULPES_SECRET_KEY" not in os.environ:
            raise ValueError("Produção exige VULPES_SECRET_KEY explícita; o segredo de desenvolvimento não pode ser usado")
        # The API may have a one-time bootstrap token, but the least-privilege worker
        # must be able to load production settings without receiving that secret.
        bootstrap = os.getenv("VULPES_BOOTSTRAP_TOKEN")
    db_url = os.getenv("DATABASE_URL", "sqlite+pysqlite:///./vulpes_work.dev.db")
    if env == "production" and not db_url.startswith(("postgresql+psycopg://", "postgresql://")):
        raise ValueError("Produção exige PostgreSQL; SQLite é permitido apenas em desenvolvimento/testes")
    raw_fake_integrations = os.getenv("VULPES_FAKE_INTEGRATIONS", "false")
    fake_integrations = raw_fake_integrations.strip().lower() in {"1", "true", "yes"}
    if env == "production" and fake_integrations:
        raise ValueError("Integrações simuladas não podem ser habilitadas em produção")
    raw_origins = os.getenv("VULPES_CORS_ORIGINS", "")
    origins = tuple(dict.fromkeys(x.strip().rstrip("/") for x in raw_origins.split(",") if x.strip()))
    if env == "production" and any(origin == "*" for origin in origins):
        raise ValueError("CORS com origem curinga não é permitido em produção")
    smtp_security = os.getenv("SMTP_SECURITY", "starttls").strip().lower()
    if smtp_security not in {"starttls", "ssl", "none"}:
        raise ValueError("SMTP_SECURITY deve ser starttls, ssl ou none")
    if os.getenv("SMTP_ENABLED", "false").lower() in {"1", "true", "yes"}:
        required_smtp = ("SMTP_HOST", "SMTP_FROM")
        missing_smtp = [name for name in required_smtp if not os.getenv(name)]
        if missing_smtp:
            raise ValueError("SMTP habilitado exige: " + ", ".join(missing_smtp))
    return Settings(
        app_env=env,  # type: ignore[arg-type]
        database_url=db_url,
        migration_database_url=os.getenv("MIGRATION_DATABASE_URL"),
        secret_key=secret,
        bootstrap_token=os.getenv("VULPES_BOOTSTRAP_TOKEN"),
        cors_origins=origins,
        api_prefix="/api/v1",
        session_ttl_seconds=max(300, int(os.getenv("SESSION_TTL_SECONDS", "43200"))),
        upload_root=os.getenv("VULPES_UPLOAD_ROOT", "./data/quarantine"),
        max_file_bytes=20 * 1024 * 1024,
        max_assignment_bytes=100 * 1024 * 1024,
        clamav_host=os.getenv("CLAMAV_HOST", "clamav").strip(),
        clamav_port=max(1, min(65535, int(os.getenv("CLAMAV_PORT", "3310")))),
        clamav_timeout_seconds=max(1.0, min(180.0, float(os.getenv("CLAMAV_TIMEOUT_SECONDS", "45")))),
        fake_integrations=fake_integrations,
        worker_poll_seconds=max(0.5, float(os.getenv("WORKER_POLL_SECONDS", "2"))),
        smtp_enabled=os.getenv("SMTP_ENABLED", "false").lower() in {"1", "true", "yes"},
        smtp_host=os.getenv("SMTP_HOST") or None,
        smtp_port=max(1, min(65535, int(os.getenv("SMTP_PORT", "587")))),
        smtp_username=os.getenv("SMTP_USERNAME") or None,
        smtp_password=os.getenv("SMTP_PASSWORD") or None,
        smtp_from=os.getenv("SMTP_FROM") or None,
        smtp_security=smtp_security,
        smtp_timeout_seconds=max(1.0, min(60.0, float(os.getenv("SMTP_TIMEOUT_SECONDS", "15")))),
    )
