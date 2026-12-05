from __future__ import annotations

import uuid
from fastapi import APIRouter, Request

from vulpes_work.api.dependencies import ContextDep, DbDep
from vulpes_work.api.helpers import request_id
from vulpes_work.modules.reviews.schemas import DecisionIn
from vulpes_work.modules.reviews.service import ReviewService

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("/inbox")
def review_inbox(ctx: ContextDep, db: DbDep) -> list[dict[str, object]]:
    return ReviewService(db).review_inbox(ctx.actor.tenant_id, ctx.actor)


@router.post("/{assignment_id}/claim", status_code=201)
def claim_review(assignment_id: uuid.UUID, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return ReviewService(db).claim_review(ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id, request_id(request))


@router.post("/{assignment_id}/decisions", status_code=201)
def decide_criterion(assignment_id: uuid.UUID, payload: DecisionIn, ctx: ContextDep,
                     db: DbDep, request: Request) -> dict[str, object]:
    return ReviewService(db).decide_criterion(ctx.actor.tenant_id, ctx.user.id, ctx.actor,
                                              assignment_id, payload.criterion_id, payload.decision,
                                              payload.comment, request_id(request))


@router.get("/{assignment_id}/history")
def review_history(assignment_id: uuid.UUID, ctx: ContextDep, db: DbDep) -> list[dict[str, object]]:
    return ReviewService(db).review_history(ctx.actor.tenant_id, ctx.actor, assignment_id)
