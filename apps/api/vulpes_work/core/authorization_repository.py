"""Persistence adapter for authorization facts shared across feature modules."""
from __future__ import annotations

import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session

from vulpes_work.domain.permissions import Actor, PermissionSnapshot
from vulpes_work.modules.identity.models import OrganizationMembership, RoleBinding
from vulpes_work.modules.work.models import AssignmentParticipant
from vulpes_work.modules.workspace.models import CommunityMembership, ProjectTeam, TeamMembership


class AuthorizationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def permission_snapshot(self, actor: Actor, community_id: uuid.UUID | None = None,
                            team_id: uuid.UUID | None = None) -> PermissionSnapshot:
        organization_active = self.session.scalar(select(OrganizationMembership.id).where(
            OrganizationMembership.tenant_id == actor.tenant_id,
            OrganizationMembership.user_id == actor.user_id,
            OrganizationMembership.status == "active",
        )) is not None
        bindings = tuple(self.session.scalars(select(RoleBinding).where(
            RoleBinding.tenant_id == actor.tenant_id,
            RoleBinding.user_id == actor.user_id,
            RoleBinding.role.in_({"owner", "admin", "master", "master_delegated", "dev_team"}),
        )).all())
        community_active = False
        if community_id is not None:
            community_active = self.session.scalar(select(CommunityMembership.id).where(
                CommunityMembership.tenant_id == actor.tenant_id,
                CommunityMembership.community_id == community_id,
                CommunityMembership.user_id == actor.user_id,
                CommunityMembership.status == "active",
            )) is not None
        team_active = False
        if team_id is not None:
            team_active = self.session.scalar(select(TeamMembership.id).where(
                TeamMembership.tenant_id == actor.tenant_id,
                TeamMembership.team_id == team_id,
                TeamMembership.user_id == actor.user_id,
                TeamMembership.status == "active",
            )) is not None
        return PermissionSnapshot(organization_active, bindings, community_active, team_active)

    def role_bindings(self, actor: Actor, roles: set[str]) -> tuple[RoleBinding, ...]:
        return tuple(self.session.scalars(select(RoleBinding).where(
            RoleBinding.tenant_id == actor.tenant_id,
            RoleBinding.user_id == actor.user_id,
            RoleBinding.role.in_(roles),
        )).all())

    def has_assignment_participation(self, actor: Actor, assignment_id: uuid.UUID) -> bool:
        return self.session.scalar(select(AssignmentParticipant.id).where(
            AssignmentParticipant.tenant_id == actor.tenant_id,
            AssignmentParticipant.assignment_id == assignment_id,
            AssignmentParticipant.user_id == actor.user_id,
        )) is not None

    def project_team_ids(self, tenant_id: uuid.UUID, project_id: uuid.UUID,
                         community_id: uuid.UUID) -> list[uuid.UUID]:
        return list(self.session.scalars(select(ProjectTeam.team_id).where(
            ProjectTeam.tenant_id == tenant_id,
            ProjectTeam.project_id == project_id,
            ProjectTeam.community_id == community_id,
        )).all())
