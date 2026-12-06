"""Persistence operations for organization, community, project and team resources."""
from __future__ import annotations

import uuid
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from vulpes_work.modules.identity.models import Organization, OrganizationMembership, RoleBinding, User
from vulpes_work.modules.workspace.models import (
    Community, CommunityMembership, Project, ProjectTeam, Team, TeamMembership,
)


class WorkspaceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def organization(self, tenant_id: uuid.UUID) -> Organization | None:
        return self.session.get(Organization, tenant_id)

    def user(self, user_id: uuid.UUID) -> User | None:
        return self.session.get(User, user_id)

    def organization_membership(self, tenant_id: uuid.UUID, user_id: uuid.UUID,
                               active_only: bool = False) -> OrganizationMembership | None:
        statement = select(OrganizationMembership).where(
            OrganizationMembership.tenant_id == tenant_id,
            OrganizationMembership.user_id == user_id,
        )
        if active_only:
            statement = statement.where(OrganizationMembership.status == "active")
        return self.session.scalar(statement)

    def organization_memberships(self, tenant_id: uuid.UUID) -> list[OrganizationMembership]:
        return list(self.session.scalars(select(OrganizationMembership).where(
            OrganizationMembership.tenant_id == tenant_id,
        )).all())

    def owner_binding(self, tenant_id: uuid.UUID, user_id: uuid.UUID) -> RoleBinding | None:
        return self.session.scalar(select(RoleBinding).where(
            RoleBinding.tenant_id == tenant_id, RoleBinding.user_id == user_id,
            RoleBinding.role == "owner", RoleBinding.scope_type == "organization",
        ))

    def role_binding(self, tenant_id: uuid.UUID, user_id: uuid.UUID, role: str,
                     scope_type: str, scope_id: uuid.UUID | None) -> RoleBinding | None:
        return self.session.scalar(select(RoleBinding).where(
            RoleBinding.tenant_id == tenant_id, RoleBinding.user_id == user_id,
            RoleBinding.role == role, RoleBinding.scope_type == scope_type,
            RoleBinding.scope_id == scope_id,
        ))

    def role_binding_by_id(self, tenant_id: uuid.UUID, binding_id: uuid.UUID) -> RoleBinding | None:
        return self.session.scalar(select(RoleBinding).where(
            RoleBinding.id == binding_id, RoleBinding.tenant_id == tenant_id,
        ))

    def role_bindings_for_user(self, tenant_id: uuid.UUID, user_id: uuid.UUID,
                               roles: tuple[str, ...]) -> list[RoleBinding]:
        return list(self.session.scalars(select(RoleBinding).where(
            RoleBinding.tenant_id == tenant_id, RoleBinding.user_id == user_id,
            RoleBinding.role.in_(roles),
        )).all())

    def community(self, tenant_id: uuid.UUID, community_id: uuid.UUID) -> Community | None:
        return self.session.scalar(select(Community).where(
            Community.id == community_id, Community.tenant_id == tenant_id,
        ))

    def team(self, tenant_id: uuid.UUID, team_id: uuid.UUID) -> Team | None:
        return self.session.scalar(select(Team).where(
            Team.id == team_id, Team.tenant_id == tenant_id,
        ))

    def project(self, tenant_id: uuid.UUID, project_id: uuid.UUID) -> Project | None:
        return self.session.scalar(select(Project).where(
            Project.id == project_id, Project.tenant_id == tenant_id,
        ))

    def community_membership(self, tenant_id: uuid.UUID, community_id: uuid.UUID,
                             user_id: uuid.UUID, active_only: bool = False) -> CommunityMembership | None:
        statement = select(CommunityMembership).where(
            CommunityMembership.tenant_id == tenant_id,
            CommunityMembership.community_id == community_id,
            CommunityMembership.user_id == user_id,
        )
        if active_only:
            statement = statement.where(CommunityMembership.status == "active")
        return self.session.scalar(statement)

    def team_membership(self, tenant_id: uuid.UUID, team_id: uuid.UUID,
                        user_id: uuid.UUID, active_only: bool = False) -> TeamMembership | None:
        statement = select(TeamMembership).where(
            TeamMembership.tenant_id == tenant_id, TeamMembership.team_id == team_id,
            TeamMembership.user_id == user_id,
        )
        if active_only:
            statement = statement.where(TeamMembership.status == "active")
        return self.session.scalar(statement)

    def team_memberships_for_user(self, tenant_id: uuid.UUID, user_id: uuid.UUID,
                                  community_id: uuid.UUID | None = None) -> list[TeamMembership]:
        statement = select(TeamMembership).where(
            TeamMembership.tenant_id == tenant_id, TeamMembership.user_id == user_id,
        )
        if community_id:
            statement = statement.where(TeamMembership.community_id == community_id)
        return list(self.session.scalars(statement).all())

    def community_memberships_for_user(self, tenant_id: uuid.UUID,
                                       user_id: uuid.UUID) -> list[CommunityMembership]:
        return list(self.session.scalars(select(CommunityMembership).where(
            CommunityMembership.tenant_id == tenant_id,
            CommunityMembership.user_id == user_id,
        )).all())

    def community_teams(self, tenant_id: uuid.UUID, community_id: uuid.UUID) -> list[Team]:
        return list(self.session.scalars(select(Team).where(
            Team.tenant_id == tenant_id, Team.community_id == community_id,
        )).all())

    def teams_for_community(self, tenant_id: uuid.UUID, community_id: uuid.UUID | None,
                            active_only: bool = True) -> list[Team]:
        statement = select(Team).where(Team.tenant_id == tenant_id)
        if active_only:
            statement = statement.where(Team.is_active.is_(True))
        if community_id:
            statement = statement.where(Team.community_id == community_id)
        return list(self.session.scalars(statement.order_by(Team.name)).all())

    def communities(self, tenant_id: uuid.UUID) -> list[Community]:
        return list(self.session.scalars(select(Community).where(
            Community.tenant_id == tenant_id, Community.is_active.is_(True),
        ).order_by(Community.name)).all())

    def projects(self, tenant_id: uuid.UUID, community_id: uuid.UUID | None = None) -> list[Project]:
        statement = select(Project).where(
            Project.tenant_id == tenant_id, Project.is_active.is_(True),
        )
        if community_id:
            statement = statement.where(Project.community_id == community_id)
        return list(self.session.scalars(statement.order_by(Project.name)).all())

    def project_team_ids(self, tenant_id: uuid.UUID, project_id: uuid.UUID) -> list[uuid.UUID]:
        return list(self.session.scalars(select(ProjectTeam.team_id).where(
            ProjectTeam.tenant_id == tenant_id, ProjectTeam.project_id == project_id,
        )).all())

    def project_with_jira_key(self, tenant_id: uuid.UUID, jira_project_key: str) -> Project | None:
        return self.session.scalar(select(Project).where(
            Project.tenant_id == tenant_id, Project.jira_project_key == jira_project_key,
        ))

    def project_team(self, tenant_id: uuid.UUID, project_id: uuid.UUID,
                     team_id: uuid.UUID) -> ProjectTeam | None:
        return self.session.scalar(select(ProjectTeam).where(
            ProjectTeam.tenant_id == tenant_id, ProjectTeam.project_id == project_id,
            ProjectTeam.team_id == team_id,
        ))

    def add_organization_membership(self, item: OrganizationMembership) -> None:
        self.session.add(item)

    def add_role_binding(self, item: RoleBinding) -> None:
        self.session.add(item)

    def delete_role_binding(self, item: RoleBinding) -> None:
        self.session.delete(item)

    def add_community(self, item: Community) -> None:
        self.session.add(item)

    def add_community_membership(self, item: CommunityMembership) -> None:
        self.session.add(item)

    def add_project(self, item: Project) -> None:
        self.session.add(item)

    def add_team(self, item: Team) -> None:
        self.session.add(item)

    def add_team_membership(self, item: TeamMembership) -> None:
        self.session.add(item)

    def add_project_team(self, item: ProjectTeam) -> None:
        self.session.add(item)

    def add(self, item: object) -> None:
        """Persist other workspace-owned objects after validation in a use case."""
        self.session.add(item)

    def flush(self) -> None:
        self.session.flush()
