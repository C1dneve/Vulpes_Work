from __future__ import annotations

import uuid
from fastapi import APIRouter, Request

from vulpes_work.api.dependencies import ContextDep, DbDep
from vulpes_work.api.helpers import request_id
from vulpes_work.modules.workspace.schemas import CommunityIn, MembershipIn, ProjectIn, RoleBindingIn, TeamIn
from vulpes_work.modules.workspace.service import WorkspaceService

router = APIRouter(tags=["organization"])


@router.get("/organizations/current")
def current_organization(ctx: ContextDep, db: DbDep) -> dict[str, object]:
    return WorkspaceService(db).current_organization(ctx.actor.tenant_id)


@router.post("/organizations/transfer-owner")
def transfer_owner(new_owner_id: uuid.UUID, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, str]:
    return WorkspaceService(db).transfer_owner(ctx.actor.tenant_id, ctx.user.id, new_owner_id, ctx.actor, request_id(request))


@router.post("/memberships", status_code=201)
def add_membership(payload: MembershipIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return WorkspaceService(db).add_membership(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload.user_id, payload.status, request_id(request))


@router.post("/role-bindings", status_code=201)
def add_role_binding(payload: RoleBindingIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return WorkspaceService(db).add_role_binding(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload.user_id, payload.role, payload.scope_type, payload.scope_id, request_id(request))


@router.delete("/role-bindings/{binding_id}")
def revoke_role_binding(binding_id: uuid.UUID, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, str]:
    return WorkspaceService(db).revoke_role_binding(ctx.actor.tenant_id, ctx.user.id, ctx.actor, binding_id, request_id(request))


@router.get("/communities")
def list_communities(ctx: ContextDep, db: DbDep) -> list[dict[str, object]]:
    return WorkspaceService(db).list_communities(ctx.actor.tenant_id, ctx.actor)


@router.post("/communities", status_code=201)
def create_community(payload: CommunityIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return WorkspaceService(db).create_community(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload.name, payload.description, request_id(request))


@router.post("/communities/{community_id}/memberships", status_code=201)
def add_community_membership(community_id: uuid.UUID, payload: MembershipIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return WorkspaceService(db).add_community_membership(ctx.actor.tenant_id, ctx.user.id, ctx.actor, community_id, payload.user_id, payload.status, request_id(request))


@router.get("/projects")
def list_projects(ctx: ContextDep, db: DbDep, community_id: uuid.UUID | None = None) -> list[dict[str, object]]:
    return WorkspaceService(db).list_projects(ctx.actor.tenant_id, ctx.actor, community_id)


@router.get("/teams")
def list_teams(ctx: ContextDep, db: DbDep, community_id: uuid.UUID | None = None) -> list[dict[str, object]]:
    return WorkspaceService(db).list_teams(ctx.actor.tenant_id, ctx.actor, community_id)


@router.post("/projects", status_code=201)
def create_project(payload: ProjectIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return WorkspaceService(db).create_project(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload, request_id(request))


@router.post("/teams", status_code=201)
def create_team(payload: TeamIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return WorkspaceService(db).create_team(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload, request_id(request))


@router.post("/teams/{team_id}/memberships", status_code=201)
def add_team_membership(team_id: uuid.UUID, payload: MembershipIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return WorkspaceService(db).add_team_membership(ctx.actor.tenant_id, ctx.user.id, ctx.actor, team_id, payload.user_id, payload.status, request_id(request))


@router.post("/projects/{project_id}/teams/{team_id}", status_code=201)
def associate_project_team(project_id: uuid.UUID, team_id: uuid.UUID, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, str]:
    return WorkspaceService(db).associate_project_team(ctx.actor.tenant_id, ctx.user.id, ctx.actor, project_id, team_id, request_id(request))
