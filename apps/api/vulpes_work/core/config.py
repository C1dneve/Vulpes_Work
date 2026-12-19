from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit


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
    identity_rate_limit_secret: str | None
    public_web_url: str
    allow_legacy_bearer: bool
    oidc_issuer: str | None
    oidc_client_id: str | None
    oidc_client_secret: str | None
    oidc_redirect_uri: str | None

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
    process_role = os.getenv("VULPES_PROCESS_ROLE", "api").strip().lower()
    if process_role not in {"api", "worker", "migrate"}:
        raise ValueError("VULPES_PROCESS_ROLE deve ser api, worker ou migrate")
    rate_limit_secret = os.getenv("IDENTITY_RATE_LIMIT_SECRET") or None
    if env == "production" and process_role == "api":
        if not rate_limit_secret:
            raise ValueError("Produção exige IDENTITY_RATE_LIMIT_SECRET explícita para a API")
        if len(rate_limit_secret.encode("utf-8")) < 32:
            raise ValueError("IDENTITY_RATE_LIMIT_SECRET deve ter pelo menos 32 bytes")
        if rate_limit_secret == secret:
            raise ValueError("IDENTITY_RATE_LIMIT_SECRET deve ser diferente de VULPES_SECRET_KEY")
    elif env != "production":
        rate_limit_secret = rate_limit_secret or secret
    elif rate_limit_secret is not None:
        if len(rate_limit_secret.encode("utf-8")) < 32:
            raise ValueError("IDENTITY_RATE_LIMIT_SECRET deve ter pelo menos 32 bytes")
        if rate_limit_secret == secret:
            raise ValueError("IDENTITY_RATE_LIMIT_SECRET deve ser diferente de VULPES_SECRET_KEY")
    raw_origins = os.getenv("VULPES_CORS_ORIGINS", "")
    origins = tuple(dict.fromkeys(x.strip().rstrip("/") for x in raw_origins.split(",") if x.strip()))
    if env == "production" and any(origin == "*" for origin in origins):
        raise ValueError("CORS com origem curinga não é permitido em produção")
    smtp_security = os.getenv("SMTP_SECURITY", "starttls").strip().lower()
    if smtp_security not in {"starttls", "ssl", "none"}:
        raise ValueError("SMTP_SECURITY deve ser starttls, ssl ou none")
    smtp_enabled = os.getenv("SMTP_ENABLED", "false").lower() in {"1", "true", "yes"}
    if env == "production" and smtp_enabled and smtp_security == "none":
        raise ValueError("Produção exige SMTP_SECURITY=starttls ou ssl; SMTP sem TLS é permitido apenas em desenvolvimento/teste")
    if smtp_enabled:
        required_smtp = ("SMTP_HOST", "SMTP_FROM")
        missing_smtp = [name for name in required_smtp if not os.getenv(name)]
        if missing_smtp:
            raise ValueError("SMTP habilitado exige: " + ", ".join(missing_smtp))
    public_web_url = os.getenv("PUBLIC_WEB_URL", "http://localhost:5173").strip().rstrip("/")
    raw_legacy_bearer = os.getenv("VULPES_ALLOW_LEGACY_BEARER", "false").strip().lower()
    if raw_legacy_bearer not in {"1", "true", "yes", "0", "false", "no"}:
        raise ValueError("VULPES_ALLOW_LEGACY_BEARER deve ser booleano")
    allow_legacy_bearer = raw_legacy_bearer in {"1", "true", "yes"}
    if env == "production" and allow_legacy_bearer:
        raise ValueError("Bearer legado não pode ser habilitado em produção")
    oidc_issuer = os.getenv("OIDC_ISSUER", "https://accounts.google.com").strip().rstrip("/") or None
    if oidc_issuer and oidc_issuer != "https://accounts.google.com":
        raise ValueError("Na Fase 1, somente Google OIDC é permitido")
    oidc_client_id = os.getenv("OIDC_CLIENT_ID", "").strip() or None
    oidc_client_secret = os.getenv("OIDC_CLIENT_SECRET", "").strip() or None
    oidc_redirect_uri = os.getenv("OIDC_REDIRECT_URI", "").strip() or None
    if bool(oidc_client_id) != bool(oidc_client_secret):
        raise ValueError("Google OIDC exige OIDC_CLIENT_ID e OIDC_CLIENT_SECRET em conjunto")
    if (oidc_client_id or oidc_client_secret) and not oidc_redirect_uri:
        raise ValueError("Google OIDC exige OIDC_REDIRECT_URI fixa; não derive o callback do Host recebido")
    if oidc_redirect_uri:
        parsed_redirect = urlsplit(oidc_redirect_uri)
        if (parsed_redirect.scheme not in {"http", "https"} or not parsed_redirect.hostname
                or parsed_redirect.username is not None or parsed_redirect.password is not None
                or parsed_redirect.query or parsed_redirect.fragment):
            raise ValueError("OIDC_REDIRECT_URI deve ser uma URL HTTP(S) válida, sem query ou fragmento")
        if not parsed_redirect.path.endswith("/api/v1/auth/oidc/callback"):
            raise ValueError("OIDC_REDIRECT_URI deve apontar para /api/v1/auth/oidc/callback")
        if env == "production" and parsed_redirect.scheme != "https":
            raise ValueError("Produção exige OIDC_REDIRECT_URI HTTPS")
    parsed_web_url = urlsplit(public_web_url)
    if (
        parsed_web_url.scheme not in {"http", "https"}
        or not parsed_web_url.hostname
        or parsed_web_url.username is not None
        or parsed_web_url.password is not None
        or parsed_web_url.query
        or parsed_web_url.fragment
    ):
        raise ValueError("PUBLIC_WEB_URL deve ser uma origem HTTP(S) válida, sem credenciais, query ou fragmento")
    if env == "production" and parsed_web_url.scheme != "https":
        raise ValueError("Produção exige PUBLIC_WEB_URL com HTTPS")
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
        smtp_enabled=smtp_enabled,
        smtp_host=os.getenv("SMTP_HOST") or None,
        smtp_port=max(1, min(65535, int(os.getenv("SMTP_PORT", "587")))),
        smtp_username=os.getenv("SMTP_USERNAME") or None,
        smtp_password=os.getenv("SMTP_PASSWORD") or None,
        smtp_from=os.getenv("SMTP_FROM") or None,
        smtp_security=smtp_security,
        smtp_timeout_seconds=max(1.0, min(60.0, float(os.getenv("SMTP_TIMEOUT_SECONDS", "15")))),
        identity_rate_limit_secret=rate_limit_secret,
        public_web_url=public_web_url,
        allow_legacy_bearer=allow_legacy_bearer,
        oidc_issuer=oidc_issuer,
        oidc_client_id=oidc_client_id,
        oidc_client_secret=oidc_client_secret,
        oidc_redirect_uri=oidc_redirect_uri,
    )
