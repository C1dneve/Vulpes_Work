from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, JSON, LargeBinary, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from vulpes_work.core.db import Base
from vulpes_work.core.model_mixins import TenantMixin, TimestampMixin, UUIDMixin, utcnow


class AuditEvent(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_audit_events"
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vw_users.id"))
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(80), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(36))
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "actor_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_audit_actor_membership"),
    )


class Notification(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_notifications"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(String(500), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(80))
    resource_id: Mapped[str | None] = mapped_column(String(80))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    group_key: Mapped[str | None] = mapped_column(String(200))
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "user_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_notification_recipient_membership", ondelete="CASCADE"),
    )


class RetentionPolicy(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_retention_policies"
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    retention_days: Mapped[int | None] = mapped_column(Integer)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vw_users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint("tenant_id", "category", name="uq_vw_retention_category"),
        CheckConstraint("retention_days IS NULL OR retention_days > 0", name="ck_vw_retention_positive"),
        ForeignKeyConstraint(["tenant_id", "approved_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_retention_approver"),
    )


class LegalHold(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_legal_holds"
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(40))
    resource_id: Mapped[str | None] = mapped_column(String(80))
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    scope_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    requested_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    approved_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    review_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint("status in ('active','released')", name="ck_vw_legal_hold_status"),
        ForeignKeyConstraint(["tenant_id", "requested_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_legal_hold_requester"),
        ForeignKeyConstraint(["tenant_id", "approved_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_legal_hold_approver"),
        Index("ix_vw_legal_hold_scope", "tenant_id", "category", "status", "resource_type", "resource_id"),
    )


class RetentionExecution(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_retention_executions"
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(200), nullable=False)
    state: Mapped[str] = mapped_column(String(24), default="running", nullable=False)
    records_examined: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_deleted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_redacted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(80))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="uq_vw_retention_execution_idempotency"),
        CheckConstraint("state in ('running','succeeded','partial_failure','failed')", name="ck_vw_retention_execution_state"),
        Index("ix_vw_retention_execution_created", "tenant_id", "created_at"),
    )
