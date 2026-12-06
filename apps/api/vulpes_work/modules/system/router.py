from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.exc import SQLAlchemyError

from vulpes_work.api.dependencies import DbDep
from vulpes_work.core.errors import PlatformError
from vulpes_work.modules.system.repository import SystemRepository
from vulpes_work.modules.system.service import SystemService

router = APIRouter(tags=["system"])


@router.get("/meta")
def meta() -> dict[str, str]:
    # Deliberately disclose only the stable service/API identity; never expose runtime settings.
    return {"service": "vulpes-work-api", "api_version": "v1"}


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "live"}


@router.get("/health/ready")
def ready(db: DbDep) -> dict[str, str]:
    try:
        return SystemService(SystemRepository(db)).readiness()
    except SQLAlchemyError as exc:
        raise PlatformError("database_unavailable", "Banco indisponível", 503) from exc
