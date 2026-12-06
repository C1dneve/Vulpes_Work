from __future__ import annotations

import uuid
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from vulpes_work.api.dependencies import ContextDep, DbDep
from vulpes_work.modules.governance.service import GovernanceService
from vulpes_work.api.helpers import request_id

router = APIRouter(tags=["governance"])


class LegalHoldCreate(BaseModel):
    category: str
    reason: str = Field(min_length=10, max_length=2000)
    resource_type: str | None = None
    resource_id: str | None = Field(default=None, max_length=80)
    review_days: int = Field(default=90, ge=1, le=90)


@router.get("/notifications")
def notifications(ctx: ContextDep, db: DbDep, unread_only: bool = False, limit: int = 50) -> list[dict[str, object]]:
    return GovernanceService(db).notifications(ctx.actor.tenant_id, ctx.user.id, unread_only, limit)


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: uuid.UUID, ctx: ContextDep, db: DbDep) -> dict[str, str]:
    return GovernanceService(db).mark_notification_read(ctx.actor.tenant_id, ctx.user.id, notification_id)


@router.get("/audit")
def list_audit(ctx: ContextDep, db: DbDep, resource_type: str | None = None, limit: int = 100) -> list[dict[str, object]]:
    return GovernanceService(db).list_audit(ctx.actor.tenant_id, ctx.actor, resource_type, limit)


@router.get("/retention")
def get_retention(ctx: ContextDep, db: DbDep) -> list[dict[str, object]]:
    return GovernanceService(db).get_retention(ctx.actor.tenant_id, ctx.actor)


@router.put("/retention/{category}")
def set_retention(category: str, retention_days: int, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return GovernanceService(db).set_retention(ctx.actor.tenant_id, ctx.user.id, ctx.actor, category, retention_days, request_id(request))


@router.get("/retention/holds")
def list_legal_holds(ctx: ContextDep, db: DbDep, include_released: bool = False) -> list[dict[str, object]]:
    return GovernanceService(db).list_legal_holds(ctx.actor.tenant_id, ctx.actor, include_released)


@router.post("/retention/holds", status_code=201)
def create_legal_hold(payload: LegalHoldCreate, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return GovernanceService(db).create_legal_hold(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload, request_id(request))


@router.post("/retention/holds/{hold_id}/release")
def release_legal_hold(hold_id: uuid.UUID, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, str]:
    return GovernanceService(db).release_legal_hold(ctx.actor.tenant_id, ctx.user.id, ctx.actor, hold_id, request_id(request))


@router.get("/retention/executions")
def list_retention_executions(ctx: ContextDep, db: DbDep, limit: int = 50) -> list[dict[str, object]]:
    return GovernanceService(db).list_retention_executions(ctx.actor.tenant_id, ctx.actor, limit)


@router.get("/organizations/export")
def export_organization(ctx: ContextDep, db: DbDep) -> dict[str, object]:
    return GovernanceService(db).export_organization(ctx.actor.tenant_id, ctx.actor)


@router.get("/search")
def global_search(q: str, ctx: ContextDep, db: DbDep) -> dict[str, object]:
    return GovernanceService(db).global_search(ctx.actor.tenant_id, ctx.actor, q)
