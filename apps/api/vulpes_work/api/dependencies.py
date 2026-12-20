from __future__ import annotations

import hmac
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, Header, Request, Response
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from vulpes_work.core.config import get_settings
from vulpes_work.core.db import get_db
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.security import authenticate_token, renew_session, resolve_session, token_hash
from vulpes_work.domain.permissions import Actor
from vulpes_work.modules.identity.models import OrganizationMembership, User, UserSession
from vulpes_work.modules.integrations.ports import GitHubGateway, JiraGateway
from vulpes_work.modules.integrations.providers import build_github_gateway, build_jira_gateway


@dataclass(frozen=True, slots=True)
class AuthenticatedSession:
    user: User
    session: UserSession
    raw_token: str
    cookie_authenticated: bool
    renewed: bool


@dataclass(frozen=True, slots=True)
class RequestContext:
    actor: Actor
    user: User
    session: UserSession


def _source_origin(request: Request) -> str | None:
    raw_origin = request.headers.get("origin")
    if raw_origin:
        candidate = raw_origin.strip()
    else:
        referer = request.headers.get("referer")
        if not referer:
            return None
        parsed_referer = urlsplit(referer)
        candidate = f"{parsed_referer.scheme}://{parsed_referer.netloc}"
    parsed = urlsplit(candidate)
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.path not in {"", "/"} or parsed.query or parsed.fragment):
        return None
    return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")


def _allowed_origins() -> set[str]:
    settings = get_settings()
    origins = {item.rstrip("/") for item in settings.cors_origins}
    parsed = urlsplit(settings.public_web_url)
    origins.add(f"{parsed.scheme}://{parsed.netloc}".rstrip("/"))
    return origins


def _validate_cookie_csrf(request: Request, session: UserSession) -> None:
    if request.method.upper() not in {"POST", "PUT", "PATCH", "DELETE"}:
        return
    origin = _source_origin(request)
    if origin is None or origin not in _allowed_origins():
        raise PlatformError("csrf_origin_rejected", "Origem da requisição não permitida", 403)
    supplied = request.headers.get("X-CSRF-Token", "")
    stored_hash = session.csrf_token_hash or ""
    if not supplied or len(supplied) > 256 or not stored_hash:
        raise PlatformError("csrf_token_required", "Token CSRF ausente ou inválido", 403)
    if not hmac.compare_digest(stored_hash, token_hash(supplied)):
        raise PlatformError("csrf_token_invalid", "Token CSRF ausente ou inválido", 403)


def _set_user_context(db: Session, user_id: uuid.UUID) -> None:
    db.info["user_id"] = str(user_id)
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('app.user_id', :user_id, true)"),
            {"user_id": str(user_id)},
        )


def current_session(
    db: Annotated[Session, Depends(get_db)],
    request: Request,
    response: Response,
) -> AuthenticatedSession:
    settings = get_settings()
    cookie_token = request.cookies.get("vw_session", "")
    authorization = request.headers.get("authorization", "")
    legacy_token = authorization[7:].strip() if authorization.startswith("Bearer ") else ""

    # Bearer is retained only as an explicitly enabled test/maintenance adapter.
    # Browser sessions in development and production always resolve from vw_session.
    use_legacy_bearer = bool(settings.allow_legacy_bearer and legacy_token)
    raw_token = legacy_token if use_legacy_bearer else cookie_token
    cookie_authenticated = bool(cookie_token) and not use_legacy_bearer
    if not raw_token:
        raise PlatformError("unauthenticated", "Autenticação necessária", 401)

    if cookie_authenticated:
        # Validate the synchronizer token and request origin before renewing the
        # session, so a rejected cross-site write cannot extend session lifetime.
        resolved = resolve_session(db, raw_token, renew=False)
        if resolved is None:
            raise PlatformError("invalid_session", "Sessão inválida ou expirada", 401)
        user, session_record, _ = resolved
        _validate_cookie_csrf(request, session_record)
        renewed = renew_session(db, session_record)
        if renewed:
            remaining = max(0, int((_aware(session_record.expires_at) - datetime.now(timezone.utc)).total_seconds()))
            response.set_cookie(
                key="vw_session", value=raw_token, max_age=remaining, path="/",
                secure=settings.production, httponly=True, samesite="lax",
            )
    else:
        user = authenticate_token(db, raw_token)
        if user is None:
            raise PlatformError("invalid_session", "Sessão inválida ou expirada", 401)
        session_record = db.scalar(select(UserSession).where(UserSession.token_hash == token_hash(raw_token)))
        if session_record is None:
            raise PlatformError("invalid_session", "Sessão inválida ou expirada", 401)
        renewed = False

    _set_user_context(db, user.id)
    result = AuthenticatedSession(
        user=user, session=session_record, raw_token=raw_token,
        cookie_authenticated=cookie_authenticated, renewed=renewed,
    )
    request.state.authenticated_session = result
    return result


CurrentSessionDep = Annotated[AuthenticatedSession, Depends(current_session)]
DbDep = Annotated[Session, Depends(get_db)]


def current_context(
    auth: CurrentSessionDep,
    db: DbDep,
    x_organization_id: Annotated[str | None, Header()] = None,
) -> RequestContext:
    user = auth.user
    if not x_organization_id:
        raise PlatformError("organization_context_required", "Informe X-Organization-ID", 400)
    try:
        tenant_id = uuid.UUID(x_organization_id)
    except ValueError as exc:
        raise PlatformError("invalid_organization", "X-Organization-ID inválido", 400) from exc

    db.info["user_id"] = str(user.id)
    db.info["tenant_id"] = str(tenant_id)
    db.info["tenant_id_uuid"] = tenant_id
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('app.user_id', :user_id, true), set_config('app.tenant_id', :tenant_id, true)"),
            {"user_id": str(user.id), "tenant_id": str(tenant_id)},
        )
    membership = db.scalar(select(OrganizationMembership).where(
        OrganizationMembership.tenant_id == tenant_id,
        OrganizationMembership.user_id == user.id,
        OrganizationMembership.status == "active",
    ))
    if membership is None:
        raise PlatformError("organization_forbidden", "Usuário não possui membership ativa nesta Organização", 403)
    actor = Actor(user_id=user.id, tenant_id=tenant_id, email=user.email)
    return RequestContext(actor=actor, user=user, session=auth.session)


ContextDep = Annotated[RequestContext, Depends(current_context)]


def get_jira_gateway() -> JiraGateway | None:
    """Compose the Jira adapter for the current API environment."""
    return build_jira_gateway(get_settings())


def get_github_gateway() -> GitHubGateway | None:
    """Compose the GitHub adapter for the current API environment."""
    return build_github_gateway(get_settings())


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value
