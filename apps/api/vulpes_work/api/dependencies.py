from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from vulpes_work.core.config import get_settings
from vulpes_work.core.db import get_db
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.security import authenticate_token
from vulpes_work.domain.permissions import Actor
from vulpes_work.modules.identity.models import OrganizationMembership, User
from vulpes_work.modules.integrations.ports import GitHubGateway, JiraGateway
from vulpes_work.modules.integrations.providers import build_github_gateway, build_jira_gateway


@dataclass(frozen=True, slots=True)
class RequestContext:
    actor: Actor
    user: User


def current_context(
    db: Annotated[Session, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
    x_organization_id: Annotated[str | None, Header()] = None,
) -> RequestContext:
    if not authorization or not authorization.startswith("Bearer "):
        raise PlatformError("unauthenticated", "Autenticação necessária", 401)
    token = authorization[7:].strip()
    user = authenticate_token(db, token)
    if user is None:
        raise PlatformError("invalid_session", "Sessão inválida ou expirada", 401)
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
        db.execute(text("SELECT set_config('app.user_id', :user_id, true), set_config('app.tenant_id', :tenant_id, true)"),
                   {"user_id": str(user.id), "tenant_id": str(tenant_id)})
    # Starting with a user-controlled tenant context is safe only because membership is then
    # required before any tenant resource is returned; PostgreSQL RLS adds a second boundary.
    membership = db.scalar(select(OrganizationMembership).where(
        OrganizationMembership.tenant_id == tenant_id,
        OrganizationMembership.user_id == user.id,
        OrganizationMembership.status == "active",
    ))
    if membership is None:
        raise PlatformError("organization_forbidden", "Usuário não possui membership ativa nesta Organização", 403)
    actor = Actor(user_id=user.id, tenant_id=tenant_id, email=user.email)
    return RequestContext(actor=actor, user=user)


ContextDep = Annotated[RequestContext, Depends(current_context)]
DbDep = Annotated[Session, Depends(get_db)]


def get_jira_gateway() -> JiraGateway | None:
    """Compose the Jira adapter for the current API environment."""
    return build_jira_gateway(get_settings())


def get_github_gateway() -> GitHubGateway | None:
    """Compose the GitHub adapter for the current API environment."""
    return build_github_gateway(get_settings())
