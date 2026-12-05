"""Identity use cases. HTTP/OIDC protocol handling stays in the router."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import secrets
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.core.security import (
    authenticate_token, constant_time_secret_matches, create_session, token_hash,
)
from vulpes_work.core.authorization import can
from vulpes_work.modules.identity.models import (
    BootstrapState, Invitation, Organization, OrganizationMembership, RoleBinding, User,
)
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

    def bootstrap_owner(self, payload: object, request_id: str | None) -> dict[str, object]:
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
        email = payload.email.strip().lower()
        if self.repository.user_by_email(email):
            raise PlatformError("email_exists", "E-mail já cadastrado", 409)
        user = User(email=email, full_name=payload.full_name.strip())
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
        from vulpes_work.modules.governance.retention_service import ensure_default_retention_policies
        ensure_default_retention_policies(self.session, organization.id, user.id)
        if state is None:
            state = BootstrapState(id=_BOOTSTRAP_ID)
            self.repository.add(state)
        state.completed_at = utcnow()
        state.completed_by = user.id
        audit(self.session, organization.id, user.id, "organization.bootstrap", "organization",
              str(organization.id), request_id)
        token, expires = create_session(self.session, user)
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("bootstrap_conflict", "Bootstrap concorreu com outra inicialização", 409) from exc
        return {
            "access_token": token, "token_type": "bearer", "expires_at": expires,
            "user": {"id": user.id, "email": user.email},
            "organization": {"id": organization.id, "name": organization.name, "slug": organization.slug},
        }

    def complete_oidc_login(self, issuer: str, info: dict[str, object]) -> str:
        subject = str(info.get("sub", "")).strip()
        email = str(info.get("email", "")).strip().lower()
        verified = bool(info.get("email_verified", False))
        if not subject or not email or not verified:
            raise PlatformError("oidc_identity_invalid", "Provedor não retornou sub e e-mail verificado", 403)
        user = self.repository.user_by_oidc(issuer, subject)
        if user is None:
            user = self.repository.user_by_email(email)
            if user and (user.oidc_subject or user.oidc_issuer):
                raise PlatformError("oidc_identity_conflict", "E-mail já vinculado a outra identidade externa", 409)
            if user is None:
                user = User(email=email, full_name=str(info.get("name") or email.split("@", 1)[0]))
                self.repository.add(user)
                self.repository.flush()
            user.oidc_issuer = issuer
            user.oidc_subject = subject
        if not user.is_active:
            raise PlatformError("user_disabled", "Conta desativada", 403)
        access_token, _expires = create_session(self.session, user)
        self.session.commit()
        return access_token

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
        token, expires = create_session(self.session, user)
        self.session.commit()
        return {"access_token": token, "token_type": "bearer", "expires_at": expires,
                "user": {"id": user.id, "email": user.email}}

    def my_organizations(self, authorization: str | None) -> dict[str, object]:
        if not authorization or not authorization.startswith("Bearer "):
            raise PlatformError("unauthenticated", "Autenticação necessária", 401)
        user = authenticate_token(self.session, authorization[7:].strip())
        if user is None:
            raise PlatformError("invalid_session", "Sessão inválida ou expirada", 401)
        self.repository.set_user_context(user.id)
        memberships = self.repository.active_organization_memberships(user.id)
        organizations = []
        for membership in memberships:
            self.repository.set_tenant_context(membership.tenant_id)
            org = self.repository.organization(membership.tenant_id)
            if org is not None and org.is_active:
                organizations.append({"id": str(org.id), "name": org.name, "slug": org.slug})
        return {"user": {"id": str(user.id), "email": user.email, "full_name": user.full_name},
                "organizations": organizations}

    @staticmethod
    def me(user: object, tenant_id: uuid.UUID) -> dict[str, object]:
        return {"id": user.id, "email": user.email, "full_name": user.full_name,
                "organization_id": tenant_id}

    def logout(self, authorization: str | None) -> dict[str, str]:
        token = authorization[7:].strip() if authorization and authorization.startswith("Bearer ") else ""
        record = self.repository.session_by_hash(token_hash(token))
        if record:
            record.revoked_at = utcnow()
            self.session.commit()
        return {"status": "logged_out"}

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

    def accept_invitation(self, authorization: str | None, organization_id: str | None,
                          token: str, request_id: str | None) -> dict[str, str]:
        if not authorization or not authorization.startswith("Bearer "):
            raise PlatformError("unauthenticated", "Autenticação necessária", 401)
        user = authenticate_token(self.session, authorization[7:].strip())
        if user is None:
            raise PlatformError("invalid_session", "Sessão inválida ou expirada", 401)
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
