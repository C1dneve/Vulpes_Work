"""Persistence queries for identities, sessions and invitations."""
from __future__ import annotations

import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session

from vulpes_work.modules.identity.models import (
    BootstrapState, Invitation, Organization, OrganizationMembership, RoleBinding, User, UserSession,
)
from vulpes_work.modules.workspace.models import Community, CommunityMembership, Team, TeamMembership


class IdentityRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def bootstrap_state(self, state_id: uuid.UUID, lock: bool = False) -> BootstrapState | None:
        statement = select(BootstrapState).where(BootstrapState.id == state_id)
        if lock:
            statement = statement.with_for_update()
        return self.session.scalar(statement)

    def has_organizations(self) -> bool:
        return self.session.scalar(select(Organization.id).limit(1)) is not None

    def user_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email))

    def user_by_oidc(self, issuer: str, subject: str) -> User | None:
        return self.session.scalar(select(User).where(User.oidc_issuer == issuer, User.oidc_subject == subject))

    def active_organization_memberships(self, user_id: uuid.UUID) -> list[OrganizationMembership]:
        return list(self.session.scalars(select(OrganizationMembership).where(
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.status == "active",
        ).order_by(OrganizationMembership.created_at)).all())

    def organization(self, organization_id: uuid.UUID) -> Organization | None:
        return self.session.get(Organization, organization_id)

    def session_by_hash(self, digest: str) -> UserSession | None:
        return self.session.scalar(select(UserSession).where(UserSession.token_hash == digest))

    def invitation_by_id(self, tenant_id: uuid.UUID, invitation_id: uuid.UUID) -> Invitation | None:
        return self.session.scalar(select(Invitation).where(
            Invitation.id == invitation_id, Invitation.tenant_id == tenant_id,
        ))

    def invitation(self, tenant_id: uuid.UUID, digest: str, lock: bool = False) -> Invitation | None:
        statement = select(Invitation).where(
            Invitation.tenant_id == tenant_id, Invitation.token_hash == digest,
        )
        if lock:
            statement = statement.with_for_update()
        return self.session.scalar(statement)

    def organization_membership(self, tenant_id: uuid.UUID, user_id: uuid.UUID) -> OrganizationMembership | None:
        return self.session.scalar(select(OrganizationMembership).where(
            OrganizationMembership.tenant_id == tenant_id,
            OrganizationMembership.user_id == user_id,
        ))

    def community(self, tenant_id: uuid.UUID, community_id: uuid.UUID | None) -> Community | None:
        if community_id is None:
            return None
        return self.session.scalar(select(Community).where(
            Community.id == community_id, Community.tenant_id == tenant_id,
        ))

    def team(self, tenant_id: uuid.UUID, team_id: uuid.UUID | None) -> Team | None:
        if team_id is None:
            return None
        return self.session.scalar(select(Team).where(Team.id == team_id, Team.tenant_id == tenant_id))

    def community_membership(self, tenant_id: uuid.UUID, community_id: uuid.UUID,
                             user_id: uuid.UUID) -> CommunityMembership | None:
        return self.session.scalar(select(CommunityMembership).where(
            CommunityMembership.tenant_id == tenant_id,
            CommunityMembership.community_id == community_id,
            CommunityMembership.user_id == user_id,
        ))

    def team_membership(self, tenant_id: uuid.UUID, team_id: uuid.UUID,
                        user_id: uuid.UUID) -> TeamMembership | None:
        return self.session.scalar(select(TeamMembership).where(
            TeamMembership.tenant_id == tenant_id,
            TeamMembership.team_id == team_id,
            TeamMembership.user_id == user_id,
        ))

    def role_binding(self, tenant_id: uuid.UUID, user_id: uuid.UUID, role: str,
                     scope_type: str, scope_id: uuid.UUID | None) -> RoleBinding | None:
        return self.session.scalar(select(RoleBinding).where(
            RoleBinding.tenant_id == tenant_id, RoleBinding.user_id == user_id,
            RoleBinding.role == role, RoleBinding.scope_type == scope_type,
            RoleBinding.scope_id == scope_id,
        ))

    def add(self, entity: object) -> None:
        self.session.add(entity)

    def add_all(self, entities: list[object]) -> None:
        self.session.add_all(entities)

    def flush(self) -> None:
        self.session.flush()

    def set_user_context(self, user_id: uuid.UUID) -> None:
        self.session.info["user_id"] = str(user_id)
        if self.session.get_bind().dialect.name == "postgresql":
            from sqlalchemy import text
            self.session.execute(text("SELECT set_config('app.user_id', :user_id, true)"),
                                 {"user_id": str(user_id)})

    def set_tenant_context(self, tenant_id: uuid.UUID, user_id: uuid.UUID | None = None) -> None:
        self.session.info["tenant_id"] = str(tenant_id)
        self.session.info["tenant_id_uuid"] = tenant_id
        if self.session.get_bind().dialect.name == "postgresql":
            from sqlalchemy import text
            if user_id is None:
                self.session.execute(text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                                     {"tenant_id": str(tenant_id)})
            else:
                self.session.execute(text("SELECT set_config('app.user_id', :user_id, true), set_config('app.tenant_id', :tenant_id, true)"),
                                     {"user_id": str(user_id), "tenant_id": str(tenant_id)})
