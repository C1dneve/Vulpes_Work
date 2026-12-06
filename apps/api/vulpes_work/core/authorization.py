"""Authorization application adapter: load facts through repositories, apply pure policies."""
from __future__ import annotations

from typing import Any
import uuid

from sqlalchemy.orm import Session

from vulpes_work.core.errors import PlatformError
from vulpes_work.core.authorization_repository import AuthorizationRepository
from vulpes_work.domain.permissions import Actor, can as policy_can, has_role as policy_has_role, resource_value


def can(session: Session, actor: Actor, action: str, resource: Any | None = None) -> bool:
    community_id = resource_value(resource, "community_id")
    team_id = resource_value(resource, "team_id")
    snapshot = AuthorizationRepository(session).permission_snapshot(actor, community_id, team_id)
    return policy_can(actor, action, resource, snapshot)


def has_role(session: Session, actor: Actor, roles: set[str], scope_type: str | None = None,
             scope_id: uuid.UUID | None = None) -> bool:
    from vulpes_work.domain.permissions import PermissionSnapshot
    bindings = AuthorizationRepository(session).role_bindings(actor, roles)
    return policy_has_role(PermissionSnapshot(True, bindings), roles, scope_type, scope_id)


def can_search_project_issues(session: Session, actor: Actor, project: Any) -> bool:
    community_id = resource_value(project, "community_id")
    project_id = resource_value(project, "id")
    if community_id is None or project_id is None:
        return False
    if can(session, actor, "issue.search", {"community_id": community_id}):
        return True
    repository = AuthorizationRepository(session)
    team_ids = repository.project_team_ids(actor.tenant_id, project_id, community_id)
    return any(can(session, actor, "issue.search", {
        "community_id": community_id, "team_id": team_id,
    }) for team_id in team_ids)


def has_assignment_participation(session: Session, actor: Actor, assignment_id: uuid.UUID) -> bool:
    return AuthorizationRepository(session).has_assignment_participation(actor, assignment_id)


def ensure_can(session: Session, actor: Actor, action: str, resource: Any | None = None) -> None:
    if not can(session, actor, action, resource):
        raise PlatformError("forbidden", "Ação não autorizada para o escopo solicitado", 403)


def ensure_master(session: Session, actor: Actor, community_id: uuid.UUID | None = None) -> None:
    if has_role(session, actor, {"master"}, "organization", None):
        return
    if community_id is not None and has_role(
        session, actor, {"master_delegated"}, "community", community_id,
    ):
        ensure_can(session, actor, "assignment.read", {"community_id": community_id})
        return
    raise PlatformError("master_required", "Ação reservada a um Master autorizado", 403)


def ensure_assignment_access(
    session: Session, actor: Actor, assignment: Any, action: str,
) -> None:
    if not can(session, actor, action, assignment):
        raise PlatformError("forbidden", "Ação não autorizada para esta atribuição", 403)
    if has_role(session, actor, {"master"}, "organization", None):
        return
    if has_role(session, actor, {"master_delegated"}, "community", assignment.community_id):
        return
    if has_role(session, actor, {"dev_team"}, "team", assignment.team_id):
        participant = has_assignment_participation(session, actor, assignment.id)
        if assignment.responsible_user_id == actor.user_id or participant:
            return
    raise PlatformError("forbidden", "Atribuição fora do escopo operacional do usuário", 403)
