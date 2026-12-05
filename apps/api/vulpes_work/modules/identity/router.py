from __future__ import annotations

import os
from urllib.parse import quote
import uuid

from fastapi import APIRouter, Header, Request
from fastapi.responses import RedirectResponse

from vulpes_work.api.dependencies import ContextDep, DbDep
from vulpes_work.api.helpers import request_id
from vulpes_work.core.errors import PlatformError
from vulpes_work.modules.identity.schemas import BootstrapIn, DevLoginIn, InvitationIn
from vulpes_work.modules.identity.service import IdentityService
from vulpes_work.services.oidc import configured_oidc_client

router = APIRouter(prefix="/auth", tags=["identity"])


@router.get("/bootstrap/status")
def bootstrap_status(db: DbDep) -> dict[str, bool]:
    return IdentityService(db).bootstrap_status()


@router.post("/bootstrap/owner", status_code=201)
def bootstrap_owner(payload: BootstrapIn, db: DbDep, request: Request) -> dict[str, object]:
    return IdentityService(db).bootstrap_owner(payload, request_id(request))


@router.get("/oidc/login")
async def oidc_login(request: Request):
    try:
        client, _issuer = configured_oidc_client()
    except (ValueError, RuntimeError) as exc:
        raise PlatformError("oidc_not_configured", str(exc), 503) from exc
    redirect_uri = os.getenv("OIDC_REDIRECT_URI", "").strip() or str(request.url_for("oidc_callback"))
    return await client.authorize_redirect(request, redirect_uri)


@router.get("/oidc/callback", name="oidc_callback")
async def oidc_callback(request: Request, db: DbDep):
    try:
        client, issuer = configured_oidc_client()
        token_data = await client.authorize_access_token(request)
    except Exception as exc:
        raise PlatformError("oidc_authentication_failed", "Não foi possível concluir o login OIDC", 401) from exc
    info = token_data.get("userinfo") or {}
    access_token = IdentityService(db).complete_oidc_login(issuer, info)
    return RedirectResponse(url=f"/#access_token={quote(access_token)}", status_code=303)


@router.post("/dev-login", status_code=201)
def dev_login(payload: DevLoginIn, db: DbDep) -> dict[str, object]:
    return IdentityService(db).dev_login(payload.email, payload.full_name)


@router.get("/organizations")
def my_organizations(request: Request, db: DbDep) -> dict[str, object]:
    return IdentityService(db).my_organizations(request.headers.get("authorization"))


@router.get("/me")
def me(ctx: ContextDep) -> dict[str, object]:
    return IdentityService.me(ctx.user, ctx.actor.tenant_id)


@router.post("/logout")
def logout(ctx: ContextDep, request: Request, db: DbDep) -> dict[str, str]:
    return IdentityService(db).logout(request.headers.get("authorization"))


@router.post("/invitations", status_code=201)
def create_invitation(payload: InvitationIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return IdentityService(db).create_invitation(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload, request_id(request))


@router.post("/invitations/accept")
def accept_invitation(token: str, request: Request, db: DbDep,
                      x_organization_id: str | None = Header(default=None)) -> dict[str, str]:
    return IdentityService(db).accept_invitation(
        request.headers.get("authorization"), x_organization_id, token, request_id(request),
    )


@router.delete("/invitations/{invitation_id}")
def revoke_invitation(invitation_id: uuid.UUID, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, str]:
    return IdentityService(db).revoke_invitation(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, invitation_id, request_id(request),
    )
