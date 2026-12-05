from __future__ import annotations

from fastapi import Request

from vulpes_work.core.authorization import ensure_can, ensure_master


def request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)
