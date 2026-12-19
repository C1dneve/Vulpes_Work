from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.sessions import SessionMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from vulpes_work.modules.identity.router import router as auth_router
from vulpes_work.modules.governance.router import router as governance_router
from vulpes_work.modules.integrations.router import router as integrations_router
from vulpes_work.modules.workspace.router import router as organization_router
from vulpes_work.modules.reviews.router import router as reviews_router
from vulpes_work.modules.system.router import router as system_router
from vulpes_work.modules.work.router import router as work_router
from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.logging import configure_logging
from vulpes_work.core.config import Settings

logger = logging.getLogger("vulpes_work.api")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging()
    app = FastAPI(
        title="Vulpes Work API",
        version="0.1.0",
        description="API da plataforma Vulpes Work; isolada do Development Analytics em Streamlit.",
        openapi_url=f"{settings.api_prefix}/openapi.json",
        docs_url=None if settings.production else f"{settings.api_prefix}/docs",
        redoc_url=None if settings.production else f"{settings.api_prefix}/redoc",
    )
    # OIDC state/nonce/PKCE context uses a distinct short-lived HttpOnly cookie.
    # It is separate from the persistent vw_session authentication cookie.
    app.add_middleware(
        SessionMiddleware, secret_key=settings.secret_key,
        session_cookie="vw_oidc_context", max_age=600,
        path=f"{settings.api_prefix}/auth/oidc", same_site="lax",
        https_only=settings.production,
    )
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type", "X-Organization-ID", "X-Request-ID", "X-CSRF-Token"],
            expose_headers=["X-Request-ID"],
        )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        supplied = request.headers.get("X-Request-ID", "")
        try:
            request_id = str(uuid.UUID(supplied))
        except (ValueError, AttributeError):
            request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info("request completed", extra={"request_id": request_id})
        return response

    @app.exception_handler(PlatformError)
    async def platform_error_handler(request: Request, exc: PlatformError):
        return JSONResponse(status_code=exc.status_code, content={
            "error": {"code": exc.code, "message": exc.message, "details": exc.details},
            "request_id": getattr(request.state, "request_id", str(uuid.uuid4())),
        }, headers=exc.headers)

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException):
        message = str(exc.detail) if isinstance(exc.detail, str) else "Requisição não autorizada"
        code = {401: "unauthenticated", 403: "forbidden", 404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
        return JSONResponse(status_code=exc.status_code, content={
            "error": {"code": code, "message": message, "details": None},
            "request_id": getattr(request.state, "request_id", str(uuid.uuid4())),
        })

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        errors = [{"loc": list(err.get("loc", ())), "msg": err.get("msg", "Valor inválido"), "type": err.get("type", "value_error")} for err in exc.errors()]
        return JSONResponse(status_code=422, content={
            "error": {"code": "validation_error", "message": "Dados da requisição inválidos", "details": errors},
            "request_id": getattr(request.state, "request_id", str(uuid.uuid4())),
        })

    @app.exception_handler(Exception)
    async def internal_error_handler(request: Request, exc: Exception):
        logger.exception("unhandled request error", extra={"request_id": getattr(request.state, "request_id", "")})
        return JSONResponse(status_code=500, content={
            "error": {"code": "internal_error", "message": "Erro interno do servidor", "details": None},
            "request_id": getattr(request.state, "request_id", str(uuid.uuid4())),
        })

    prefix = settings.api_prefix
    app.include_router(system_router, prefix=prefix)
    app.include_router(auth_router, prefix=prefix)
    app.include_router(organization_router, prefix=prefix)
    app.include_router(integrations_router, prefix=prefix)
    app.include_router(work_router, prefix=prefix)
    app.include_router(reviews_router, prefix=prefix)
    app.include_router(governance_router, prefix=prefix)
    return app


app = create_app()
