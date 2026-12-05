from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, JSON, LargeBinary, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from vulpes_work.core.db import Base
from vulpes_work.core.model_mixins import TenantMixin, TimestampMixin, UUIDMixin, utcnow


class IntegrationConnection(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_integration_connections"
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(500))
    external_instance_id: Mapped[str | None] = mapped_column(String(200))
    encrypted_credentials: Mapped[bytes | None] = mapped_column(LargeBinary)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    connection_status: Mapped[str] = mapped_column(String(30), default="configured", nullable=False)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    disabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint("provider in ('jira','github')", name="ck_vw_integration_provider"),
        UniqueConstraint("tenant_id", "id", name="uq_vw_integration_tenant_id"),
    )


class SyncedIssue(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_synced_issues"
    connection_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_integration_connections.id", ondelete="CASCADE"), nullable=False)
    instance_id: Mapped[str] = mapped_column(String(200), nullable=False)
    issue_id: Mapped[str] = mapped_column(String(100), nullable=False)
    issue_key: Mapped[str] = mapped_column(String(80), nullable=False)
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(String(100))
    external_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sync_state: Mapped[str] = mapped_column(String(20), default="fresh", nullable=False)
    raw_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "connection_id", "instance_id", "issue_id", name="uq_vw_synced_issue_identity"),
        ForeignKeyConstraint(["tenant_id", "connection_id"], ["vw_integration_connections.tenant_id", "vw_integration_connections.id"], name="fk_vw_synced_issue_connection_tenant", ondelete="CASCADE"),
    )


class SyncRun(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_sync_runs"
    connection_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_integration_connections.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="queued", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    items_seen: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(80))
    error_message: Mapped[str | None] = mapped_column(Text)
    checkpoint: Mapped[str | None] = mapped_column(String(500))
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "connection_id"], ["vw_integration_connections.tenant_id", "vw_integration_connections.id"], name="fk_vw_sync_run_connection_tenant", ondelete="CASCADE"),
    )
