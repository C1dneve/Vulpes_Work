"""Identity use cases. HTTP/OIDC protocol handling stays in the router."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.core.security import (
    constant_time_secret_matches, create_session, token_hash,
)
from vulpes_work.core.passwords import verify_password
from vulpes_work.core.authorization import can
from vulpes_work.modules.identity.models import (
    BootstrapState, EmailVerification, ExternalIdentity, IdentitySecurityEvent, Invitation, Organization,
    OrganizationMembership, RoleBinding, User, UserSession,
)
from vulpes_work.modules.identity.local_auth import LocalAuthService, normalize_email
from vulpes_work.services.mail import Mailer
from vulpes_work.modules.identity.repository import IdentityRepository
from vulpes_work.modules.workspace.models import CommunityMembership, TeamMembership
from vulpes_work.modules.governance.audit import audit

_BOOTSTRAP_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


class IdentityService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = IdentityRepository(session)

    def bootstrap_status(self) -> dict[str, bool]:
        state = self.repository.bootstrap_state(_BOOTSTRAP_ID)
        completed = bool(state and state.completed_at)
        if not completed:
            completed = self.repository.has_organizations()
        return {"completed": completed}

    def bootstrap_owner(
        self, payload: object, request_id: str | None, mailer: Mailer | None = None,
    ) -> dict[str, object]:
        settings = get_settings()
        if not settings.bootstrap_token:
            raise PlatformError("bootstrap_disabled", "Bootstrap indisponível: token operacional não configurado", 503)
        if not constant_time_secret_matches(settings.bootstrap_token, payload.token):
            raise PlatformError("bootstrap_forbidden", "Token de bootstrap inválido", 403)
        state = self.repository.bootstrap_state(_BOOTSTRAP_ID, lock=True)
        if state and state.completed_at:
            raise PlatformError("bootstrap_completed", "Bootstrap do primeiro Owner já foi consumido", 409)
        if self.repository.has_organizations():
            raise PlatformError("bootstrap_completed", "Já existe uma Organização; bootstrap inicial indisponível", 409)

        normalized_email = normalize_email(payload.email)
        if self.repository.user_by_email(normalized_email):
            raise PlatformError("email_exists", "E-mail já cadastrado", 409)

        # Normal bootstrap follows the same identity creation, password policy,
        # Argon2id hashing and verification-email path as public registration.
        # The old token-only path survives solely for tests that explicitly enable
        # VULPES_ALLOW_LEGACY_BEARER; it is forbidden in production by Settings.
        local_auth = LocalAuthService(self.session, mailer) if mailer is not None else None
        verification: EmailVerification | None = None
        raw_verification_token: str | None = None
        if payload.password:
            if local_auth is None:
                raise PlatformError("bootstrap_mailer_unavailable", "Serviço de e-mail indisponível", 503)
            user, verification, raw_verification_token = local_auth.prepare_unverified_account(
                normalized_email, payload.full_name, payload.password,
            )
        elif settings.allow_legacy_bearer:
            user = User(email=normalized_email, full_name=payload.full_name.strip())
        else:
            raise PlatformError(
                "bootstrap_password_required", "Defina uma senha para a conta inicial", 422,
            )

        organization = Organization(
            id=uuid.uuid4(), slug=payload.organization_slug, name=payload.organization_name.strip(),
        )
        self.repository.set_tenant_context(organization.id)
        self.repository.add_all([user, organization])
        self.repository.flush()
        self.repository.add(OrganizationMembership(tenant_id=organization.id, user_id=user.id, status="active"))
        self.repository.flush()
        self.repository.add(RoleBinding(
            tenant_id=organization.id, user_id=user.id, role="owner", scope_type="organization",
            scope_id=None, granted_by=user.id,
        ))
        if verification is not None:
            verification.user_id = user.id
            self.repository.add(verification)
            self.session.add(IdentitySecurityEvent(
                user_id=user.id, event_type="account.registered", metadata_json={"source": "bootstrap"},
            ))
        from vulpes_work.modules.governance.retention_service import ensure_default_retention_policies
        ensure_default_retention_policies(self.session, organization.id, user.id)
        if state is None:
            state = BootstrapState(id=_BOOTSTRAP_ID)
            self.repository.add(state)
        state.completed_at = utcnow()
        state.completed_by = user.id
        audit(self.session, organization.id, user.id, "organization.bootstrap", "organization",
              str(organization.id), request_id)

        # Only the explicit legacy test adapter issues a bootstrap Bearer. Normal
        # browser onboarding does not authenticate the Owner before email verify.
        legacy_session: tuple[str, str, object] | None = None
        if settings.allow_legacy_bearer:
            legacy_session = create_session(self.session, user)
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("bootstrap_conflict", "Bootstrap concorreu com outra inicialização", 409) from exc

        result: dict[str, object] = {
            "status": "created",
            "email_verification_required": verification is not None,
            "email_delivery_configured": settings.smtp_enabled,
            "user": {"id": user.id, "email": user.email},
            "organization": {"id": organization.id, "name": organization.name, "slug": organization.slug},
        }
        if legacy_session is not None:
            token, csrf_token, expires = legacy_session
            result.update({"_session_cookie_token": token, "_csrf_token": csrf_token, "expires_at": expires})
            result["access_token"] = token
            result["token_type"] = "bearer"
        if verification is not None and raw_verification_token and local_auth is not None:
            # SMTP failures are neutralized by the same mail service used by
            # public registration. The one-time bootstrap stays consumed and
            # the Owner can safely request a verification resend afterwards.
            local_auth.send_verification(user, raw_verification_token)
        return result

    def dev_login(self, email: str, full_name: str) -> dict[str, object]:
        settings = get_settings()
        if settings.production:
            raise PlatformError("disabled", "Login de desenvolvimento está desabilitado", 404)
        normalized_email = email.strip().lower()
        user = self.repository.user_by_email(normalized_email)
        if user is None:
            user = User(email=normalized_email, full_name=full_name.strip())
            self.repository.add(user)
            self.repository.flush()
        token, csrf_token, expires = create_session(self.session, user)
        self.session.commit()
        result: dict[str, object] = {
            "_session_cookie_token": token, "_csrf_token": csrf_token, "expires_at": expires,
            "user": {"id": user.id, "email": user.email},
        }
        # Explicitly test-only compatibility; never emitted in normal development
        # or production HTTP responses.
        if settings.allow_legacy_bearer:
            result["access_token"] = token
            result["token_type"] = "bearer"
        return result

    def my_organizations_for_user(self, user: User) -> dict[str, object]:
        self.repository.set_user_context(user.id)
        memberships = self.repository.active_organization_memberships(user.id)
        organizations = []
        for membership in memberships:
            self.repository.set_tenant_context(membership.tenant_id, user.id)
            org = self.repository.organization(membership.tenant_id)
            if org is not None and org.is_active:
                organizations.append({"id": str(org.id), "name": org.name, "slug": org.slug})
        return {"user": {"id": str(user.id), "email": user.email, "full_name": user.full_name},
                "organizations": organizations}

    @staticmethod
    def me(user: object, tenant_id: uuid.UUID) -> dict[str, object]:
        return {"id": user.id, "email": user.email, "full_name": user.full_name,
                "organization_id": tenant_id}

    def logout_session(self, session_record: UserSession) -> dict[str, str]:
        if session_record.revoked_at is None:
            session_record.revoked_at = utcnow()
            self.session.add(IdentitySecurityEvent(
                user_id=session_record.user_id, event_type="session.logout",
                metadata_json={},
            ))
            self.session.commit()
        return {"status": "logged_out"}

    def logout_all(self, user_id: uuid.UUID) -> dict[str, str]:
        now = utcnow()
        records = self.session.scalars(select(UserSession).where(
            UserSession.user_id == user_id, UserSession.revoked_at.is_(None),
        ).with_for_update()).all()
        for item in records:
            item.revoked_at = now
        self.session.add(IdentitySecurityEvent(
            user_id=user_id, event_type="session.logout_all", metadata_json={"revoked_count": len(records)},
        ))
        self.session.commit()
        return {"status": "logged_out_all", "revoked_sessions": str(len(records))}

    def google_login(self, issuer: str, claims: dict[str, object], request_id: str | None = None) -> dict[str, object]:
        from vulpes_work.modules.identity.local_auth import normalize_email

        subject = str(claims.get("sub", "")).strip()
        if not subject or issuer != "https://accounts.google.com" or claims.get("email_verified") is not True:
            raise PlatformError("oidc_identity_invalid", "Identidade Google inválida ou e-mail não verificado", 401)
        identity = self.session.scalar(select(ExternalIdentity).where(
            ExternalIdentity.provider == "google", ExternalIdentity.issuer == issuer,
            ExternalIdentity.subject == subject,
        ).with_for_update())
        try:
            if identity is not None:
                user = self.session.get(User, identity.user_id)
                if user is None or not user.is_active:
                    raise PlatformError("user_disabled", "Conta indisponível", 403)
            else:
                email = normalize_email(str(claims.get("email", "")))
                user = self.repository.user_by_email(email)
                if user is not None:
                    # Never link or authenticate an existing local account by e-mail equality.
                    raise PlatformError(
                        "oidc_local_account_exists",
                        "Esta conta já existe. Entre pelo método cadastrado e associe o Google nas configurações da conta.",
                        409,
                    )
                display_name = str(claims.get("name") or email.split("@", 1)[0]).strip()[:160]
                user = User(email=email, full_name=display_name or email.split("@", 1)[0], email_verified_at=utcnow())
                self.session.add(user)
                self.session.flush()
                identity = ExternalIdentity(
                    user_id=user.id, provider="google", issuer=issuer, subject=subject,
                )
                self.session.add(identity)
                self.session.flush()
                self.session.add(IdentitySecurityEvent(
                    user_id=user.id, event_type="google.account_created", provider="google",
                    external_identity_id=identity.id, request_id=request_id, metadata_json={},
                ))
            token, csrf_token, expires = create_session(self.session, user)
            self.session.add(IdentitySecurityEvent(
                user_id=user.id, event_type="google.login_succeeded", provider="google",
                external_identity_id=identity.id if identity else None,
                request_id=request_id, metadata_json={},
            ))
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("oidc_identity_conflict", "Identidade Google ou e-mail já cadastrado", 409) from exc
        return {
            "_session_cookie_token": token, "_csrf_token": csrf_token, "expires_at": expires,
            "user": {"id": str(user.id), "email": user.email, "full_name": user.full_name},
        }

    def link_google_identity(
        self, user: User, issuer: str, claims: dict[str, object], request_id: str | None = None,
    ) -> dict[str, str]:
        subject = str(claims.get("sub", "")).strip()
        if issuer != "https://accounts.google.com" or not subject or claims.get("email_verified") is not True:
            raise PlatformError("oidc_identity_invalid", "Identidade Google não verificada", 403)
        existing = self.session.scalar(select(ExternalIdentity).where(
            ExternalIdentity.provider == "google", ExternalIdentity.issuer == issuer,
            ExternalIdentity.subject == subject,
        ).with_for_update())
        if existing is not None:
            code = "oidc_identity_already_linked" if existing.user_id == user.id else "oidc_identity_in_use"
            message = "Esta identidade Google já está vinculada a esta conta" if existing.user_id == user.id else "Esta identidade Google pertence a outra conta"
            raise PlatformError(code, message, 409)
        legacy_conflict = self.session.scalar(select(User.id).where(
            User.oidc_issuer == issuer, User.oidc_subject == subject, User.id != user.id,
        ))
        if legacy_conflict is not None:
            raise PlatformError("oidc_identity_in_use", "Esta identidade Google pertence a outra conta", 409)
        if user.oidc_subject and (user.oidc_subject != subject or user.oidc_issuer != issuer):
            raise PlatformError("oidc_legacy_identity_conflict", "A conta possui outra identidade legada vinculada", 409)

        identity = ExternalIdentity(user_id=user.id, provider="google", issuer=issuer, subject=subject)
        try:
            self.session.add(identity)
            self.session.flush()
            # Keep legacy columns synchronized for the remainder of M1 compatibility.
            user.oidc_issuer = issuer
            user.oidc_subject = subject
            self.session.add(IdentitySecurityEvent(
                user_id=user.id, event_type="google.identity_linked", provider="google",
                external_identity_id=identity.id, request_id=request_id, metadata_json={},
            ))
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("oidc_identity_in_use", "Esta identidade Google pertence a outra conta", 409) from exc
        return {"status": "linked", "provider": "google"}

    def create_invitation(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                          payload: object, request_id: str | None) -> dict[str, object]:
        if not can(self.session, actor, "members.manage"):
            raise PlatformError("forbidden", "Ação não autorizada para o escopo solicitado", 403)
        if payload.role in {"admin", "master"} and (payload.scope_type != "organization" or payload.scope_id is not None):
            raise PlatformError("invalid_scope", "Admin e Master central exigem escopo organization sem scope_id", 422)
        if payload.role == "master_delegated":
            if payload.scope_type != "community" or payload.scope_id is None:
                raise PlatformError("invalid_scope", "Master delegado exige escopo de Comunidade", 422)
            community = self.repository.community(tenant_id, payload.scope_id)
            if community is None:
                raise PlatformError("scope_not_found", "Comunidade do convite não encontrada nesta Organização", 404)
        if payload.role == "dev_team":
            if payload.scope_type != "team" or payload.scope_id is None:
                raise PlatformError("invalid_scope", "DEV TEAM exige escopo de Time", 422)
            team = self.repository.team(tenant_id, payload.scope_id)
            if team is None:
                raise PlatformError("scope_not_found", "Time do convite não encontrado nesta Organização", 404)
        raw = secrets.token_urlsafe(36)
        item = Invitation(
            tenant_id=tenant_id, email=payload.email.strip().lower(), role=payload.role,
            scope_type=payload.scope_type, scope_id=payload.scope_id, token_hash=token_hash(raw),
            expires_at=datetime.now(timezone.utc) + timedelta(days=7), created_by=user_id,
        )
        self.repository.add(item)
        audit(self.session, tenant_id, user_id, "invitation.created", "invitation", str(item.id), request_id)
        self.session.commit()
        return {"id": item.id, "email": item.email, "role": item.role, "expires_at": item.expires_at,
                "organization_id": tenant_id, "acceptance_token": raw, "delivery": "not_sent"}

    def accept_invitation(self, user: User, organization_id: str | None,
                          token: str, request_id: str | None) -> dict[str, str]:
        try:
            tenant_id = uuid.UUID(organization_id or "")
        except ValueError as exc:
            raise PlatformError("organization_context_required", "Informe X-Organization-ID válido para aceitar o convite", 400) from exc
        self.repository.set_tenant_context(tenant_id, user.id)
        item = self.repository.invitation(tenant_id, token_hash(token), lock=True)
        if item is None or item.revoked_at or item.accepted_at:
            raise PlatformError("invitation_invalid", "Convite inválido, revogado ou já utilizado", 404)
        expires = item.expires_at if item.expires_at.tzinfo else item.expires_at.replace(tzinfo=timezone.utc)
        if expires <= datetime.now(timezone.utc) or item.email != user.email.lower():
            raise PlatformError("invitation_invalid", "Convite expirado ou destinado a outro e-mail", 403)

        membership = self.repository.organization_membership(tenant_id, user.id)
        if membership is None:
            self.repository.add(OrganizationMembership(tenant_id=tenant_id, user_id=user.id, status="active"))
            self.repository.flush()
        else:
            membership.status = "active"

        if item.role == "master_delegated":
            community = self.repository.community(tenant_id, item.scope_id)
            if community is None:
                raise PlatformError("invitation_scope_invalid", "Comunidade do convite não está mais disponível", 409)
            community_membership = self.repository.community_membership(tenant_id, community.id, user.id)
            if community_membership is None:
                self.repository.add(CommunityMembership(tenant_id=tenant_id, community_id=community.id,
                                                         user_id=user.id, status="active"))
            else:
                community_membership.status = "active"
        elif item.role == "dev_team":
            team = self.repository.team(tenant_id, item.scope_id)
            if team is None:
                raise PlatformError("invitation_scope_invalid", "Time do convite não está mais disponível", 409)
            community_membership = self.repository.community_membership(tenant_id, team.community_id, user.id)
            if community_membership is None:
                self.repository.add(CommunityMembership(tenant_id=tenant_id, community_id=team.community_id,
                                                         user_id=user.id, status="active"))
            else:
                community_membership.status = "active"
            team_membership = self.repository.team_membership(tenant_id, team.id, user.id)
            if team_membership is None:
                self.repository.add(TeamMembership(tenant_id=tenant_id, team_id=team.id,
                                                   community_id=team.community_id, user_id=user.id,
                                                   status="active"))
            else:
                team_membership.status = "active"

        binding = self.repository.role_binding(tenant_id, user.id, item.role, item.scope_type, item.scope_id)
        if binding is None:
            self.repository.add(RoleBinding(
                tenant_id=tenant_id, user_id=user.id, role=item.role, scope_type=item.scope_type,
                scope_id=item.scope_id, granted_by=item.created_by,
            ))
        item.accepted_at = utcnow()
        audit(self.session, tenant_id, user.id, "invitation.accepted", "invitation", str(item.id), request_id)
        self.session.commit()
        return {"status": "accepted", "organization_id": str(tenant_id), "role": item.role}

    def revoke_invitation(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                          invitation_id: uuid.UUID, request_id: str | None) -> dict[str, str]:
        if not can(self.session, actor, "members.manage"):
            raise PlatformError("forbidden", "Ação não autorizada para o escopo solicitado", 403)
        item = self.repository.invitation_by_id(tenant_id, invitation_id)
        if item is None:
            raise PlatformError("not_found", "Convite não encontrado", 404)
        item.revoked_at = utcnow()
        audit(self.session, tenant_id, user_id, "invitation.revoked", "invitation", str(item.id), request_id)
        self.session.commit()
        return {"status": "revoked"}
