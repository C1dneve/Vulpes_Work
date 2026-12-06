from __future__ import annotations

import uuid
from fastapi import APIRouter, Query, Request

from vulpes_work.api.dependencies import ContextDep, DbDep
from vulpes_work.api.helpers import request_id
from vulpes_work.modules.integrations.schemas import IntegrationCredentialsIn, IntegrationIn
from vulpes_work.modules.integrations.service import IntegrationService

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("")
def list_integrations(ctx: ContextDep, db: DbDep) -> list[dict[str, object]]:
    return IntegrationService(db).list_integrations(ctx.actor.tenant_id, ctx.actor)


@router.post("", status_code=201)
def create_integration(payload: IntegrationIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return IntegrationService(db).create_integration(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload, request_id(request))


@router.put("/{connection_id}/credentials")
def set_integration_credentials(connection_id: uuid.UUID, payload: IntegrationCredentialsIn,
                                ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return IntegrationService(db).set_credentials(ctx.actor.tenant_id, ctx.user.id, ctx.actor,
                                                   connection_id, payload.credentials, request_id(request))


@router.post("/{connection_id}/credentials/rotate")
def rotate_integration_credentials(connection_id: uuid.UUID, ctx: ContextDep, db: DbDep,
                                   request: Request) -> dict[str, object]:
    return IntegrationService(db).rotate_credentials(ctx.actor.tenant_id, ctx.user.id, ctx.actor,
                                                      connection_id, request_id(request))


@router.delete("/{connection_id}/credentials")
def revoke_integration_credentials(connection_id: uuid.UUID, ctx: ContextDep, db: DbDep,
                                   request: Request) -> dict[str, object]:
    return IntegrationService(db).revoke_credentials(ctx.actor.tenant_id, ctx.user.id, ctx.actor,
                                                      connection_id, request_id(request))


@router.post("/{connection_id}/disable")
def disable_integration(connection_id: uuid.UUID, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return IntegrationService(db).disable(ctx.actor.tenant_id, ctx.user.id, ctx.actor, connection_id, request_id(request))


@router.post("/{connection_id}/sync", status_code=202)
def sync_now(connection_id: uuid.UUID, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return IntegrationService(db).sync_now(ctx.actor.tenant_id, ctx.user.id, ctx.actor, connection_id, request_id(request))


@router.get("/{connection_id}/health")
def integration_health(connection_id: uuid.UUID, ctx: ContextDep, db: DbDep) -> dict[str, object]:
    return IntegrationService(db).health(ctx.actor.tenant_id, ctx.actor, connection_id)


@router.get("/issues/search")
def search_issues(ctx: ContextDep, db: DbDep, q: str = Query(min_length=1, max_length=200),
                  project_id: uuid.UUID | None = None) -> list[dict[str, object]]:
    return IntegrationService(db).search_issues(ctx.actor.tenant_id, ctx.actor, q, project_id)


@router.get("/{connection_id}/github/suggestions")
def github_suggestions(connection_id: uuid.UUID, assignment_id: uuid.UUID, q: str,
                       ctx: ContextDep, db: DbDep) -> list[dict[str, object]]:
    return IntegrationService(db).github_suggestions(ctx.actor.tenant_id, ctx.actor, connection_id, assignment_id, q)


@router.post("/{connection_id}/github/suggestions/accept", status_code=201)
def accept_github_suggestion(connection_id: uuid.UUID, assignment_id: uuid.UUID, criterion_id: uuid.UUID,
                             external_id: str, title: str, url: str, ctx: ContextDep,
                             db: DbDep, request: Request) -> dict[str, object]:
    return IntegrationService(db).accept_github_suggestion(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, connection_id, assignment_id,
        criterion_id, external_id, title, url, request_id(request),
    )
