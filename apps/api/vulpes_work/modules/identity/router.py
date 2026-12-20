from __future__ import annotations

import hmac
import secrets
import uuid
from datetime import datetime, timezone
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import select

from vulpes_work.api.dependencies import (
    ContextDep, CurrentSessionDep, DbDep,
)
from vulpes_work.api.helpers import request_id
from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.core.passwords import verify_password
from vulpes_work.core.security import resolve_session, token_hash
from vulpes_work.modules.identity.models import ExternalIdentity, IdentitySecurityEvent, UserSession
from vulpes_work.modules.identity.schemas import (
    BootstrapIn, DevLoginIn, EmailTokenIn, ForgotPasswordIn, GoogleLinkStartIn,
    InvitationIn, LoginIn, RegisterIn, ResendVerificationIn, ResetPasswordIn,
)
from vulpes_work.modules.identity.service import IdentityService
from vulpes_work.modules.identity.rate_limit import PersistentRateLimiter
from vulpes_work.modules.identity.local_auth import LocalAuthService
from vulpes_work.services.mail import Mailer, build_mailer
from vulpes_work.services.oidc import configured_oidc_client

router = APIRouter(prefix="/auth", tags=["identity"])


def get_identity_mailer() -> Mailer:
    return build_mailer()


def _request_ip(request: Request) -> str:
    # Do not trust X-Forwarded-For here. A reverse proxy must be configured to
    # supply a trusted ASGI client address before IP-based limits are relied on.
    return request.client.host if request.client is not None else "unknown"


def _set_session_cookie(response: Response, token: str, expires_at: datetime) -> None:
    settings = get_settings()
    remaining = max(0, int((expires_at - utcnow()).total_seconds()))
    response.set_cookie(
        key="vw_session", value=token, max_age=remaining, path="/",
        secure=settings.production, httponly=True, samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"


def _clear_session_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key="vw_session", path="/", secure=settings.production,
        httponly=True, samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"


def _oidc_redirect_uri(request: Request) -> str:
    settings = get_settings()
    return settings.oidc_redirect_uri or str(request.url_for("oidc_callback"))


def _validated_claims(info: object, issuer: str, client_id: str | None) -> dict[str, object]:
    if not hasattr(info, "get"):
        raise PlatformError("oidc_authentication_failed", "Não foi possível validar a identidade Google", 401)
    claims = dict(info)
    subject = str(claims.get("sub", "")).strip()
    claimed_issuer = claims.get("iss")
    if claimed_issuer is not None and claimed_issuer != issuer:
        raise PlatformError("oidc_authentication_failed", "Não foi possível validar a identidade Google", 401)
    audience = claims.get("aud")
    if audience is not None and client_id:
        audiences = {audience} if isinstance(audience, str) else set(audience) if isinstance(audience, (list, tuple)) else set()
        if client_id not in audiences:
            raise PlatformError("oidc_authentication_failed", "Não foi possível validar a identidade Google", 401)
    # Authlib validates signature, issuer, audience, exp, nonce and the ID Token
    # before exposing userinfo. This layer additionally requires a stable subject
    # and a verified email claim for both login and linking.
    if issuer != "https://accounts.google.com" or not subject or claims.get("email_verified") is not True:
        raise PlatformError("oidc_authentication_failed", "Não foi possível validar a identidade Google", 401)
    return claims


MailerDep = Annotated[Mailer, Depends(get_identity_mailer)]


@router.post("/register", status_code=202)
def register(payload: RegisterIn, request: Request, db: DbDep, mailer: MailerDep) -> dict[str, object]:
    return LocalAuthService(db, mailer).register(
        payload.email, payload.full_name, payload.password, _request_ip(request),
    )


@router.post("/login")
def login(
    payload: LoginIn, request: Request, response: Response, db: DbDep, mailer: MailerDep,
) -> dict[str, object]:
    result = LocalAuthService(db, mailer).login(
        payload.email, payload.password, _request_ip(request),
    )
    session_token = str(result.pop("_session_cookie_token"))
    result.pop("_csrf_token", None)
    _set_session_cookie(response, session_token, result["expires_at"])
    return result


@router.post("/email/verify")
def verify_email(payload: EmailTokenIn, db: DbDep, mailer: MailerDep) -> dict[str, str]:
    return LocalAuthService(db, mailer).verify_email(payload.token)


@router.post("/email/resend", status_code=202)
def resend_email(payload: ResendVerificationIn, request: Request, db: DbDep, mailer: MailerDep) -> dict[str, object]:
    return LocalAuthService(db, mailer).resend_verification(payload.email, _request_ip(request))


@router.post("/password/forgot", status_code=202)
def forgot_password(payload: ForgotPasswordIn, request: Request, db: DbDep, mailer: MailerDep) -> dict[str, object]:
    return LocalAuthService(db, mailer).forgot_password(payload.email, _request_ip(request))


@router.post("/password/reset")
def reset_password(payload: ResetPasswordIn, db: DbDep, mailer: MailerDep) -> dict[str, str]:
    return LocalAuthService(db, mailer).reset_password(payload.token, payload.new_password)


@router.get("/bootstrap/status")
def bootstrap_status(db: DbDep) -> dict[str, bool]:
    return IdentityService(db).bootstrap_status()


@router.post("/bootstrap/owner", status_code=201)
def bootstrap_owner(
    payload: BootstrapIn, db: DbDep, request: Request, response: Response, mailer: MailerDep,
) -> dict[str, object]:
    result = IdentityService(db).bootstrap_owner(payload, request_id(request), mailer)
    session_token = result.pop("_session_cookie_token", None)
    result.pop("_csrf_token", None)
    if session_token:
        _set_session_cookie(response, str(session_token), result["expires_at"])
    else:
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
    return result


@router.post("/dev-login", status_code=201)
def dev_login(payload: DevLoginIn, db: DbDep, response: Response) -> dict[str, object]:
    result = IdentityService(db).dev_login(payload.email, payload.full_name)
    session_token = str(result.pop("_session_cookie_token"))
    result.pop("_csrf_token", None)
    _set_session_cookie(response, session_token, result["expires_at"])
    return result


@router.get("/session")
def session_status(auth: CurrentSessionDep, response: Response, db: DbDep) -> dict[str, object]:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return {
        "authenticated": True,
        "user": {
            "id": str(auth.user.id), "email": auth.user.email,
            "full_name": auth.user.full_name,
            "email_verified": auth.user.email_verified_at is not None,
        },
        "session": {
            "id": str(auth.session.id), "expires_at": auth.session.expires_at,
            "absolute_expires_at": auth.session.absolute_expires_at,
        },
        "auth_methods": {
            "local_password": bool(auth.user.password_hash),
            "google_linked": db.scalar(select(ExternalIdentity.id).where(
                ExternalIdentity.user_id == auth.user.id,
                ExternalIdentity.provider == "google",
            )) is not None,
        },
    }


@router.get("/csrf")
def csrf_token(auth: CurrentSessionDep, db: DbDep, response: Response) -> dict[str, str]:
    # Tokens are intentionally rotated on fetch because only the digest is stored.
    # Frontend code should fetch once during bootstrap and refresh after a 403 CSRF.
    raw = secrets.token_urlsafe(32)
    auth.session.csrf_token_hash = token_hash(raw)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return {"csrf_token": raw}


@router.post("/logout")
def logout(auth: CurrentSessionDep, db: DbDep, response: Response) -> dict[str, str]:
    result = IdentityService(db).logout_session(auth.session)
    _clear_session_cookie(response)
    return result


@router.post("/logout-all")
def logout_all(auth: CurrentSessionDep, db: DbDep, response: Response) -> dict[str, str]:
    result = IdentityService(db).logout_all(auth.user.id)
    _clear_session_cookie(response)
    return result


@router.get("/organizations")
def my_organizations(auth: CurrentSessionDep, db: DbDep) -> dict[str, object]:
    return IdentityService(db).my_organizations_for_user(auth.user)


@router.get("/me")
def me(ctx: ContextDep) -> dict[str, object]:
    return IdentityService.me(ctx.user, ctx.actor.tenant_id)


@router.post("/invitations", status_code=201)
def create_invitation(payload: InvitationIn, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, object]:
    return IdentityService(db).create_invitation(ctx.actor.tenant_id, ctx.user.id, ctx.actor, payload, request_id(request))


@router.post("/invitations/accept")
def accept_invitation(
    token: str, auth: CurrentSessionDep, request: Request, db: DbDep,
    x_organization_id: str | None = Header(default=None),
) -> dict[str, str]:
    return IdentityService(db).accept_invitation(auth.user, x_organization_id, token, request_id(request))


@router.delete("/invitations/{invitation_id}")
def revoke_invitation(invitation_id: uuid.UUID, ctx: ContextDep, db: DbDep, request: Request) -> dict[str, str]:
    return IdentityService(db).revoke_invitation(
        ctx.actor.tenant_id, ctx.user.id, ctx.actor, invitation_id, request_id(request),
    )


def _protect_oidc_response(response: Response) -> Response:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.get("/oidc/login")
async def oidc_login(request: Request):
    try:
        client, _issuer = configured_oidc_client()
    except (ValueError, RuntimeError) as exc:
        raise PlatformError("oidc_not_configured", "Login Google não está configurado", 503) from exc
    request.session.clear()
    request.session["vulpes_oidc_intent"] = "login"
    response = await client.authorize_redirect(request, _oidc_redirect_uri(request))
    return _protect_oidc_response(response)


@router.post("/oidc/link/start")
async def oidc_link_start(
    payload: GoogleLinkStartIn, request: Request, auth: CurrentSessionDep, db: DbDep,
):
    if not auth.cookie_authenticated:
        raise PlatformError("reauthentication_required", "A associação Google exige uma sessão de navegador", 401)
    if not auth.user.password_hash:
        raise PlatformError("reauthentication_unavailable", "Esta conta não possui senha local para reautenticação", 409)
    reauth_subject = f"{auth.user.id}\0{_request_ip(request)}"
    limiter = PersistentRateLimiter(db)
    reauth_limit = limiter.consume("google_link_reauthentication", reauth_subject, 5, 900)
    limiter.reject_if_limited(reauth_limit)
    if not verify_password(payload.password, auth.user.password_hash):
        raise PlatformError("reauthentication_failed", "Não foi possível confirmar o controle da conta", 401)
    limiter.clear("google_link_reauthentication", reauth_subject)
    db.commit()
    try:
        client, _issuer = configured_oidc_client()
    except (ValueError, RuntimeError) as exc:
        raise PlatformError("oidc_not_configured", "Associação Google não está configurada", 503) from exc

    request.session.clear()
    request.session["vulpes_oidc_intent"] = "link"
    request.session["vulpes_oidc_user_id"] = str(auth.user.id)
    request.session["vulpes_oidc_session_hash"] = token_hash(auth.raw_token)
    request.session["vulpes_oidc_reauthenticated_at"] = utcnow().isoformat()
    redirect_response = await client.authorize_redirect(request, _oidc_redirect_uri(request))
    # The React app starts linking via fetch so it can supply the CSRF header.
    # Return the validated authorization URL as JSON; SessionMiddleware still
    # serializes the temporary OIDC state cookie on the response.
    if "application/json" in request.headers.get("accept", ""):
        location = redirect_response.headers.get("location")
        if not location:
            raise PlatformError("oidc_authorization_failed", "Não foi possível iniciar o Google", 502)
        json_response = JSONResponse({"authorization_url": location})
        return _protect_oidc_response(json_response)
    return _protect_oidc_response(redirect_response)


@router.get("/oidc/callback", name="oidc_callback")
async def oidc_callback(request: Request, db: DbDep):
    intent = request.session.get("vulpes_oidc_intent", "login")
    link_user_id = request.session.get("vulpes_oidc_user_id")
    link_session_hash = request.session.get("vulpes_oidc_session_hash")
    reauthenticated_at = request.session.get("vulpes_oidc_reauthenticated_at")
    try:
        client, issuer = configured_oidc_client()
        token_data = await client.authorize_access_token(request)
        claims = _validated_claims(token_data.get("userinfo"), issuer, getattr(client, "client_id", None))

        if intent == "link":
            raw_session = request.cookies.get("vw_session", "")
            if (not raw_session or not link_user_id or not link_session_hash
                    or not hmac.compare_digest(token_hash(raw_session), str(link_session_hash))):
                raise PlatformError("oidc_link_session_invalid", "A sessão original não está mais ativa", 401)
            resolved = resolve_session(db, raw_session, renew=False)
            if resolved is None:
                raise PlatformError("oidc_link_session_invalid", "A sessão original não está mais ativa", 401)
            user, _session_record, _renewed = resolved
            if str(user.id) != str(link_user_id) or not reauthenticated_at:
                raise PlatformError("oidc_link_session_invalid", "A sessão original não está mais ativa", 401)
            try:
                reauthenticated = datetime.fromisoformat(str(reauthenticated_at))
            except ValueError as exc:
                raise PlatformError("oidc_link_reauthentication_expired", "Reautenticação expirada", 401) from exc
            reauthentication_age = (
                utcnow() - reauthenticated.replace(tzinfo=reauthenticated.tzinfo or timezone.utc)
            ).total_seconds()
            if reauthentication_age < -30 or reauthentication_age > 600:
                raise PlatformError("oidc_link_reauthentication_expired", "Reautenticação expirada", 401)
            IdentityService(db).link_google_identity(user, issuer, claims, request_id(request))
            redirect = RedirectResponse(
                url=f"{get_settings().public_web_url}/account/security?google=linked", status_code=303,
            )
        elif intent == "login":
            result = IdentityService(db).google_login(issuer, claims, request_id(request))
            token = str(result.pop("_session_cookie_token"))
            result.pop("_csrf_token", None)
            redirect = RedirectResponse(url=f"{get_settings().public_web_url}/login?oidc=success", status_code=303)
            _set_session_cookie(redirect, token, result["expires_at"])
        else:
            raise PlatformError("oidc_flow_invalid", "Fluxo de autenticação inválido", 401)

        redirect.headers["Cache-Control"] = "no-store"
        redirect.headers["Referrer-Policy"] = "no-referrer"
        return redirect
    except PlatformError as exc:
        # The provider returns an authorization code in the callback query.
        # Always redirect away from that URL, including expected identity/link
        # conflicts, so codes and provider parameters are not left in browser history.
        if intent == "link":
            target = f"{get_settings().public_web_url}/account/security?google=failed"
        elif exc.code == "oidc_local_account_exists":
            target = f"{get_settings().public_web_url}/login?oidc=use_local_login"
        else:
            target = f"{get_settings().public_web_url}/login?oidc=failed"
        redirect = RedirectResponse(target, status_code=303)
        redirect.headers["Cache-Control"] = "no-store"
        redirect.headers["Referrer-Policy"] = "no-referrer"
        return redirect
    except Exception:
        target = (
            f"{get_settings().public_web_url}/account/security?google=failed"
            if intent == "link" else f"{get_settings().public_web_url}/login?oidc=failed"
        )
        redirect = RedirectResponse(target, status_code=303)
        redirect.headers["Cache-Control"] = "no-store"
        redirect.headers["Referrer-Policy"] = "no-referrer"
        return redirect
    finally:
        # Authlib consumes the authorization state; clearing all flow state also
        # prevents callback replay or reuse of account-linking intent.
        request.session.clear()
