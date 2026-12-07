from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from vulpes_work.api.dependencies import ContextDep, DbDep, get_github_gateway, get_jira_gateway
from vulpes_work.api.helpers import request_id
from vulpes_work.modules.integrations.ports import GitHubGateway, JiraGateway
from vulpes_work.modules.integrations.schemas import IntegrationCredentialsIn, IntegrationIn
from vulpes_work.modules.integrations.service import IntegrationService


def get_integration_service(
    db: DbDep,
    jira_gateway: Annotated[JiraGateway | None, Depends(get_jira_gateway)],
    github_gateway: Annotated[GitHubGateway | None, Depends(get_github_gateway)],
) -> IntegrationService:
    """API composition root: inject configured gateway implementations into the service."""
    return IntegrationService(db, jira_gateway=jira_gateway, github_gateway=github_gateway)


IntegrationServiceDep = Annotated[IntegrationService, Depends(get_integration_service)]

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("")
def list_integrations(ctx: ContextDep, service: IntegrationServiceDep) -> list[dict[str, object]]:
    return service.list_integrations(ctx.actor.tenant_id, ctx.actor)


@router.post("", status_code=201)
def create_integration(payload: IntegrationIn, ctx: ContextDep, service: IntegrationServiceDep, request: Request) -> dict[str, object]:
    return service.create_integration(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload, request_id(request))


@router.put("/{connection_id}/credentials")
def set_integration_credentials(connection_id: uuid.UUID, payload: IntegrationCredentialsIn,
                                ctx: ContextDep, service: IntegrationServiceDep, request: Request) -> dict[str, object]:
    return service.set_credentials(ctx.actor.tenant_id, ctx.user.id, ctx.actor,
                                                   connection_id, payload.credentials, request_id(request))


@router.post("/{connection_id}/credentials/rotate")
def rotate_integration_credentials(connection_id: uuid.UUID, ctx: ContextDep, service: IntegrationServiceDep,
                                   request: Request) -> dict[str, object]:
    return service.rotate_credentials(ctx.actor.tenant_id, ctx.user.id, ctx.actor,
                                                      connection_id, request_id(request))


@router.delete("/{connection_id}/credentials")
def revoke_integration_credentials(connection_id: uuid.UUID, ctx: ContextDep, service: IntegrationServiceDep,
                                   request: Request) -> dict[str, object]:
    return service.revoke_credentials(ctx.actor.tenant_id, ctx.user.id, ctx.actor,
                                                      connection_id, request_id(request))


@router.post("/{connection_id}/disable")
def disable_integration(connection_id: uuid.UUID, ctx: ContextDep, service: IntegrationServiceDep, request: Request) -> dict[str, object]:
    return service.disable(ctx.actor.tenant_id, ctx.user.id, ctx.actor, connection_id, request_id(request))


@router.post("/{connection_id}/sync", status_code=202)
def sync_now(connection_id: uuid.UUID, ctx: ContextDep, service: IntegrationServiceDep, request: Request) -> dict[str, object]:
    return service.sync_now(ctx.actor.tenant_id, ctx.user.id, ctx.actor, connection_id, request_id(request))


@router.get("/{connection_id}/health")
def integration_health(connection_id: uuid.UUID, ctx: ContextDep, service: IntegrationServiceDep) -> dict[str, object]:
    return service.health(ctx.actor.tenant_id, ctx.actor, connection_id)


@router.get("/issues/search")
def search_issues(ctx: ContextDep, service: IntegrationServiceDep, q: str = Query(min_length=1, max_length=200),
                  project_id: uuid.UUID | None = None) -> list[dict[str, object]]:
    return service.search_issues(ctx.actor.tenant_id, ctx.actor, q, project_id)


@router.get("/{connection_id}/github/suggestions")
def github_suggestions(connection_id: uuid.UUID, assignment_id: uuid.UUID, q: str,
                       ctx: ContextDep, service: IntegrationServiceDep) -> list[dict[str, object]]:
    return service.github_suggestions(ctx.actor.tenant_id, ctx.actor, connection_id, assignment_id, q)


@router.post("/{connection_id}/github/suggestions/accept", status_code=201)
def accept_github_suggestion(connection_id: uuid.UUID, assignment_id: uuid.UUID, criterion_id: uuid.UUID,
                             external_id: str, title: str, url: str, ctx: ContextDep,
                             service: IntegrationServiceDep, request: Request) -> dict[str, object]:
    return service.accept_github_suggestion(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, connection_id, assignment_id,
        criterion_id, external_id, title, url, request_id(request),
    )
