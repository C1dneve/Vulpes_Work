"""Pure authorization policies and actor/value objects (no persistence access)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
import uuid


ADMIN_ACTIONS = {
    "organization.manage", "members.manage", "roles.manage", "community.create", "community.manage",
    "integration.manage", "retention.manage", "audit.read", "organization.export",
}
WORK_ACTIONS = {
    "assignment.read", "assignment.create", "assignment.update", "assignment.cancel", "assignment.reopen",
    "assignment.comment", "criterion.manage", "evidence.add", "review.submit", "review.claim", "review.decide",
    "issue.search", "github.suggest", "notification.read", "view.manage",
}


@dataclass(frozen=True, slots=True)
class Actor:
    user_id: uuid.UUID
    tenant_id: uuid.UUID
    email: str


@dataclass(frozen=True, slots=True)
class PermissionSnapshot:
    organization_active: bool
    bindings: tuple[Any, ...]
    community_active: bool = False
    team_active: bool = False


def resource_value(resource: Any | None, key: str) -> uuid.UUID | None:
    if resource is None:
        return None
    value = resource.get(key) if isinstance(resource, dict) else getattr(resource, key, None)
    if value is None:
        return None
    try:
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


def has_role(snapshot: PermissionSnapshot, roles: set[str],
             scope_type: str | None = None, scope_id: uuid.UUID | None = None) -> bool:
    return any(
        binding.role in roles
        and (scope_type is None or binding.scope_type == scope_type)
        and (scope_id is None or binding.scope_id == scope_id)
        for binding in snapshot.bindings
    )


def can(actor: Actor, action: str, resource: Any | None,
        snapshot: PermissionSnapshot) -> bool:
    """Central deny-by-default policy, independent of SQLAlchemy/session state."""
    if not snapshot.organization_active:
        return False
    community_id = resource_value(resource, "community_id")
    team_id = resource_value(resource, "team_id")
    bindings = snapshot.bindings
    if action in ADMIN_ACTIONS:
        return any(
            item.scope_type == "organization" and item.scope_id is None
            and item.role in {"owner", "admin"} for item in bindings
        )
    if action not in WORK_ACTIONS:
        return False
    for binding in bindings:
        if binding.role == "master" and binding.scope_type == "organization" and binding.scope_id is None:
            return True
        if (binding.role == "master_delegated" and binding.scope_type == "community"
                and community_id and binding.scope_id == community_id and snapshot.community_active):
            return True
        if (binding.role == "dev_team" and action in {
                "assignment.read", "assignment.update", "assignment.comment", "criterion.manage",
                "evidence.add", "review.submit", "issue.search", "notification.read", "view.manage",
            } and binding.scope_type == "team" and team_id and binding.scope_id == team_id
                and snapshot.team_active and snapshot.community_active):
            # Assignment-specific responsibility/participation is checked by the caller.
            return True
    return False
