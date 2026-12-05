"""HTTP adapters for assignment, evidence and personal work preferences."""
from __future__ import annotations

import uuid
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import FileResponse

from vulpes_work.api.dependencies import ContextDep, DbDep
from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.modules.work.schemas import (
    AssignmentIn,
    CommentIn,
    CriterionIn,
    EvidenceIn,
    SavedViewIn,
    TransitionIn,
)
from vulpes_work.modules.work.service import WorkService

router = APIRouter(tags=["work"])


def _service(db: DbDep) -> WorkService:
    return WorkService(db)


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


@router.get("/assignments")
def list_assignments(ctx: ContextDep, db: DbDep, state: str | None = None,
                    project_id: uuid.UUID | None = None, limit: int = 50) -> list[dict[str, object]]:
    return _service(db).list_assignments(ctx.actor.tenant_id, ctx.actor, state, project_id, limit)


@router.post("/assignments", status_code=201)
def create_assignment(payload: AssignmentIn, ctx: ContextDep, db: DbDep,
                      request: Request) -> dict[str, object]:
    return _service(db).create_assignment(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload, _request_id(request),
    )


@router.get("/assignments/{assignment_id}")
def get_assignment(assignment_id: uuid.UUID, ctx: ContextDep,
                   db: DbDep) -> dict[str, object]:
    return _service(db).get_assignment(ctx.actor.tenant_id, ctx.actor, assignment_id)


@router.get("/assignments/{assignment_id}/history")
def get_assignment_history(assignment_id: uuid.UUID, ctx: ContextDep,
                           db: DbDep) -> list[dict[str, object]]:
    return _service(db).get_assignment_history(ctx.actor.tenant_id, ctx.actor, assignment_id)


@router.post("/assignments/{assignment_id}/transition")
def transition_assignment(assignment_id: uuid.UUID, payload: TransitionIn, ctx: ContextDep,
                          db: DbDep, request: Request) -> dict[str, object]:
    return _service(db).transition_assignment(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id,
        payload.target_state, payload.justification, _request_id(request),
    )


@router.post("/assignments/{assignment_id}/cancel")
def cancel_assignment(assignment_id: uuid.UUID, payload: TransitionIn, ctx: ContextDep,
                      db: DbDep, request: Request) -> dict[str, object]:
    if payload.target_state != "cancelled" or not payload.justification:
        raise PlatformError("justification_required", "Cancelamento exige target_state=cancelled e justificativa", 422)
    return _service(db).transition_assignment(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id,
        payload.target_state, payload.justification, _request_id(request),
    )


@router.post("/assignments/{assignment_id}/reopen")
def reopen_assignment(assignment_id: uuid.UUID, mode: Literal["same", "new"], justification: str,
                      ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return _service(db).reopen_assignment(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id,
        mode, justification, _request_id(request),
    )


@router.post("/assignments/{assignment_id}/comments", status_code=201)
def add_comment(assignment_id: uuid.UUID, payload: CommentIn, ctx: ContextDep,
                db: DbDep, request: Request) -> dict[str, object]:
    return _service(db).add_comment(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id,
        payload.body, _request_id(request),
    )


@router.post("/assignments/{assignment_id}/criteria", status_code=201)
def add_criterion(assignment_id: uuid.UUID, payload: CriterionIn, ctx: ContextDep,
                  db: DbDep, request: Request) -> dict[str, object]:
    return _service(db).add_criterion(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id,
        payload, _request_id(request),
    )


@router.put("/assignments/{assignment_id}/criteria/{criterion_id}")
def update_criterion(assignment_id: uuid.UUID, criterion_id: uuid.UUID, payload: CriterionIn,
                     ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return _service(db).update_criterion(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id,
        criterion_id, payload, _request_id(request),
    )


@router.post("/assignments/{assignment_id}/criteria/{criterion_id}/not-applicable")
def mark_not_applicable(assignment_id: uuid.UUID, criterion_id: uuid.UUID, justification: str,
                        ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return _service(db).mark_not_applicable(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id,
        criterion_id, justification, _request_id(request),
    )


@router.post("/assignments/{assignment_id}/criteria/{criterion_id}/evidence", status_code=201)
def add_evidence(assignment_id: uuid.UUID, criterion_id: uuid.UUID, payload: EvidenceIn,
                 ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return _service(db).add_evidence(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id,
        criterion_id, payload, _request_id(request),
    )


@router.post("/assignments/{assignment_id}/criteria/{criterion_id}/files", status_code=202)
def upload_evidence_file(assignment_id: uuid.UUID, criterion_id: uuid.UUID,
                         ctx: ContextDep, db: DbDep, request: Request,
                         file: UploadFile = File(...)) -> dict[str, object]:
    # Bound the read at the HTTP boundary; the service validates the content and limits.
    max_bytes = get_settings().max_file_bytes
    content = file.file.read(max_bytes + 1)
    return _service(db).upload_evidence_file(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id, criterion_id,
        file.filename, file.content_type, content, _request_id(request),
    )


@router.get("/evidence/{evidence_id}/download")
def download_evidence_file(evidence_id: uuid.UUID, ctx: ContextDep,
                           db: DbDep) -> FileResponse:
    download = _service(db).download_evidence_file(ctx.actor.tenant_id, ctx.actor, evidence_id)
    filename = quote(download.filename, safe="")
    return FileResponse(
        download.path,
        media_type=download.media_type,
        filename=download.filename,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
            "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
        },
    )


@router.post("/assignments/{assignment_id}/submit-review", status_code=202)
def submit_review(assignment_id: uuid.UUID, ctx: ContextDep, db: DbDep,
                  request: Request) -> dict[str, object]:
    return _service(db).submit_review(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id, _request_id(request),
    )


@router.post("/assignment-templates", status_code=201)
def create_template(community_id: uuid.UUID, name: str, criteria: list[CriterionIn],
                    ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return _service(db).create_template(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, community_id,
        name, criteria, _request_id(request),
    )


@router.post("/assignments/{assignment_id}/apply-template")
def apply_template(assignment_id: uuid.UUID, template_id: uuid.UUID, confirmed: bool,
                   ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return _service(db).apply_template(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, assignment_id,
        template_id, confirmed, _request_id(request),
    )


@router.get("/views")
def list_saved_views(ctx: ContextDep, db: DbDep) -> list[dict[str, object]]:
    return _service(db).list_saved_views(ctx.actor.tenant_id, ctx.user.id)


@router.post("/views", status_code=201)
def create_saved_view(payload: SavedViewIn, ctx: ContextDep,
                      db: DbDep) -> dict[str, object]:
    return _service(db).create_saved_view(ctx.actor.tenant_id, ctx.user.id, payload)


@router.put("/preferences/{key}")
def set_preference(key: str, value: dict[str, object], ctx: ContextDep,
                   db: DbDep) -> dict[str, object]:
    return _service(db).set_preference(ctx.actor.tenant_id, ctx.user.id, key, value)
