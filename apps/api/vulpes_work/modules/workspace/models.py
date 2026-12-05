from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, JSON, LargeBinary, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from vulpes_work.core.db import Base
from vulpes_work.core.model_mixins import TenantMixin, TimestampMixin, UUIDMixin, utcnow


class Community(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_communities"
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_vw_community_name"),
        UniqueConstraint("tenant_id", "id", name="uq_vw_community_tenant_id"),
        ForeignKeyConstraint(["tenant_id", "created_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_community_creator_membership"),
    )


class CommunityMembership(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_community_memberships"
    community_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_communities.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "community_id", "user_id", name="uq_vw_community_member"),
        ForeignKeyConstraint(["tenant_id", "community_id"], ["vw_communities.tenant_id", "vw_communities.id"], name="fk_vw_community_membership_community", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "user_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_community_membership_org_user", ondelete="CASCADE"),
    )


class Project(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_projects"
    community_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_communities.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    jira_project_key: Mapped[str | None] = mapped_column(String(80))
    required_criteria: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "community_id", "name", name="uq_vw_project_name"),
        UniqueConstraint("tenant_id", "jira_project_key", name="uq_vw_project_tenant_jira_key"),
        UniqueConstraint("tenant_id", "id", "community_id", name="uq_vw_project_tenant_id_community"),
        ForeignKeyConstraint(["tenant_id", "community_id"], ["vw_communities.tenant_id", "vw_communities.id"], name="fk_vw_project_community_tenant"),
    )


class Team(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_teams"
    community_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_communities.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "community_id", "name", name="uq_vw_team_name"),
        UniqueConstraint("tenant_id", "id", name="uq_vw_team_tenant_id"),
        UniqueConstraint("tenant_id", "id", "community_id", name="uq_vw_team_tenant_id_community"),
        ForeignKeyConstraint(["tenant_id", "community_id"], ["vw_communities.tenant_id", "vw_communities.id"], name="fk_vw_team_community_tenant"),
    )


class TeamMembership(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_team_memberships"
    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_teams.id", ondelete="CASCADE"), nullable=False)
    community_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_communities.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "team_id", "user_id", name="uq_vw_team_member"),
        ForeignKeyConstraint(["tenant_id", "team_id", "community_id"], ["vw_teams.tenant_id", "vw_teams.id", "vw_teams.community_id"], name="fk_vw_team_membership_team_community", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "community_id", "user_id"], ["vw_community_memberships.tenant_id", "vw_community_memberships.community_id", "vw_community_memberships.user_id"], name="fk_vw_team_membership_community_user", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "user_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_team_membership_org_user", ondelete="CASCADE"),
    )


class ProjectTeam(UUIDMixin, TenantMixin, Base):
    __tablename__ = "vw_project_teams"
    community_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_communities.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_projects.id", ondelete="CASCADE"), nullable=False)
    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_teams.id", ondelete="CASCADE"), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "project_id", "team_id", name="uq_vw_project_team"),
        ForeignKeyConstraint(["tenant_id", "project_id", "community_id"], ["vw_projects.tenant_id", "vw_projects.id", "vw_projects.community_id"], name="fk_vw_project_team_project_community", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "team_id", "community_id"], ["vw_teams.tenant_id", "vw_teams.id", "vw_teams.community_id"], name="fk_vw_project_team_team_community", ondelete="CASCADE"),
    )
