from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, JSON, LargeBinary, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from vulpes_work.core.db import Base
from vulpes_work.core.model_mixins import TenantMixin, TimestampMixin, UUIDMixin, utcnow


class Assignment(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_assignments"
    community_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_communities.id"), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_projects.id"), nullable=False)
    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_teams.id"), nullable=False)
    jira_connection_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_integration_connections.id"), nullable=False)
    jira_instance_id: Mapped[str] = mapped_column(String(200), nullable=False)
    jira_issue_id: Mapped[str] = mapped_column(String(100), nullable=False)
    jira_issue_key: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description_snapshot: Mapped[str | None] = mapped_column(Text)
    state: Mapped[str] = mapped_column(String(30), default="assigned", nullable=False)
    is_active_issue_link: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    responsible_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vw_users.id"))
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    content_redacted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint("state in ('draft','assigned','in_progress','in_review','changes_requested','approved','completed','cancelled')", name="ck_vw_assignment_state"),
        UniqueConstraint("tenant_id", "id", name="uq_vw_assignment_tenant_id"),
        UniqueConstraint("tenant_id", "id", "team_id", name="uq_vw_assignment_tenant_id_team"),
        Index("uq_vw_assignment_active_issue", "tenant_id", "jira_connection_id", "jira_instance_id", "jira_issue_id", unique=True, postgresql_where=text("is_active_issue_link = true"), sqlite_where=text("is_active_issue_link = 1")),
        ForeignKeyConstraint(["tenant_id", "project_id", "community_id"], ["vw_projects.tenant_id", "vw_projects.id", "vw_projects.community_id"], name="fk_vw_assignment_project_community"),
        ForeignKeyConstraint(["tenant_id", "team_id", "community_id"], ["vw_teams.tenant_id", "vw_teams.id", "vw_teams.community_id"], name="fk_vw_assignment_team_community"),
        ForeignKeyConstraint(["tenant_id", "jira_connection_id"], ["vw_integration_connections.tenant_id", "vw_integration_connections.id"], name="fk_vw_assignment_jira_connection_tenant"),
        ForeignKeyConstraint(["tenant_id", "created_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_assignment_creator_membership"),
        ForeignKeyConstraint(["tenant_id", "team_id", "responsible_user_id"], ["vw_team_memberships.tenant_id", "vw_team_memberships.team_id", "vw_team_memberships.user_id"], name="fk_vw_assignment_responsible_team_member"),
        ForeignKeyConstraint(["tenant_id", "jira_connection_id", "jira_instance_id", "jira_issue_id"], ["vw_synced_issues.tenant_id", "vw_synced_issues.connection_id", "vw_synced_issues.instance_id", "vw_synced_issues.issue_id"], name="fk_vw_assignment_synced_issue"),
    )


class AssignmentParticipant(UUIDMixin, TenantMixin, Base):
    __tablename__ = "vw_assignment_participants"
    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_assignments.id", ondelete="CASCADE"), nullable=False)
    team_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_teams.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "assignment_id", "user_id", name="uq_vw_assignment_participant"),
        ForeignKeyConstraint(["tenant_id", "assignment_id", "team_id"], ["vw_assignments.tenant_id", "vw_assignments.id", "vw_assignments.team_id"], name="fk_vw_assignment_participant_assignment_team", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "team_id", "user_id"], ["vw_team_memberships.tenant_id", "vw_team_memberships.team_id", "vw_team_memberships.user_id"], name="fk_vw_assignment_participant_team_member", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "user_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_assignment_participant_org_user", ondelete="CASCADE"),
    )


class AssignmentComment(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_assignment_comments"
    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_assignments.id", ondelete="CASCADE"), nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "assignment_id"], ["vw_assignments.tenant_id", "vw_assignments.id"], name="fk_vw_assignment_comment_assignment", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "author_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_assignment_comment_author"),
    )


class AssignmentStateEvent(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_assignment_state_events"
    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_assignments.id", ondelete="CASCADE"), nullable=False)
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    from_state: Mapped[str] = mapped_column(String(30), nullable=False)
    to_state: Mapped[str] = mapped_column(String(30), nullable=False)
    justification: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "assignment_id"], ["vw_assignments.tenant_id", "vw_assignments.id"], name="fk_vw_assignment_event_assignment", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "actor_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_assignment_event_actor"),
    )


class AssignmentTemplate(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_assignment_templates"
    community_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_communities.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    checklist: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "community_id"], ["vw_communities.tenant_id", "vw_communities.id"], name="fk_vw_assignment_template_community", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "created_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_assignment_template_creator"),
    )


class AcceptanceCriterion(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_acceptance_criteria"
    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_assignments.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    markdown: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(20), default="vulpes", nullable=False)
    required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_not_applicable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    na_justification: Mapped[str | None] = mapped_column(Text)
    na_approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vw_users.id"))
    __table_args__ = (
        CheckConstraint("source in ('jira','vulpes','template')", name="ck_vw_criterion_source"),
        UniqueConstraint("tenant_id", "id", name="uq_vw_criterion_tenant_id"),
        UniqueConstraint("tenant_id", "assignment_id", "id", name="uq_vw_criterion_assignment_identity"),
        ForeignKeyConstraint(["tenant_id", "assignment_id"], ["vw_assignments.tenant_id", "vw_assignments.id"], name="fk_vw_criterion_assignment_tenant", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "na_approved_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_criterion_na_approver"),
    )


class CriterionVersion(UUIDMixin, TenantMixin, Base):
    __tablename__ = "vw_criterion_versions"
    criterion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_acceptance_criteria.id", ondelete="CASCADE"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    markdown: Mapped[str] = mapped_column(Text, nullable=False)
    changed_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "criterion_id", "version", name="uq_vw_criterion_version"),
        ForeignKeyConstraint(["tenant_id", "criterion_id"], ["vw_acceptance_criteria.tenant_id", "vw_acceptance_criteria.id"], name="fk_vw_criterion_version_criterion", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "changed_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_criterion_version_actor"),
    )


class Evidence(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_evidence"
    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_assignments.id", ondelete="CASCADE"), nullable=False)
    criterion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_acceptance_criteria.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    file_name: Mapped[str | None] = mapped_column(String(255))
    mime_type: Mapped[str | None] = mapped_column(String(160))
    size_bytes: Mapped[int | None] = mapped_column(Integer)
    storage_key: Mapped[str | None] = mapped_column(String(500))
    verification_state: Mapped[str] = mapped_column(String(20), default="not_applicable", nullable=False)
    sha256: Mapped[str | None] = mapped_column(String(64))
    scan_engine: Mapped[str | None] = mapped_column(String(40))
    scan_error: Mapped[str | None] = mapped_column(String(240))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    __table_args__ = (
        CheckConstraint("kind in ('text','link','file')", name="ck_vw_evidence_kind"),
        CheckConstraint("verification_state in ('not_applicable','quarantine','verified','rejected')", name="ck_vw_evidence_verification"),
        ForeignKeyConstraint(["tenant_id", "assignment_id"], ["vw_assignments.tenant_id", "vw_assignments.id"], name="fk_vw_evidence_assignment_tenant", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "assignment_id", "criterion_id"], ["vw_acceptance_criteria.tenant_id", "vw_acceptance_criteria.assignment_id", "vw_acceptance_criteria.id"], name="fk_vw_evidence_criterion_assignment", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "created_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_evidence_creator"),
    )


class UserPreference(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_user_preferences"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False)
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", "key", name="uq_vw_user_preference"),
        ForeignKeyConstraint(["tenant_id", "user_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_user_preference_membership", ondelete="CASCADE"),
    )


class SavedView(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_saved_views"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    filters: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", "name", name="uq_vw_saved_view_name"),
        ForeignKeyConstraint(["tenant_id", "user_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_saved_view_membership", ondelete="CASCADE"),
    )
