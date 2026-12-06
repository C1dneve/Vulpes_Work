from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, JSON, LargeBinary, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from vulpes_work.core.db import Base
from vulpes_work.core.model_mixins import TenantMixin, TimestampMixin, UUIDMixin, utcnow


class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "vw_users"
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    oidc_issuer: Mapped[str | None] = mapped_column(String(500))
    oidc_subject: Mapped[str | None] = mapped_column(String(255), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Organization(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "vw_organizations"
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class OrganizationMembership(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_organization_memberships"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    __table_args__ = (UniqueConstraint("tenant_id", "user_id", name="uq_vw_org_membership_user"), CheckConstraint("status in ('invited','active','suspended','removed')", name="ck_vw_org_membership_status"))


class RoleBinding(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_role_bindings"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False)
    scope_type: Mapped[str] = mapped_column(String(20), nullable=False)
    scope_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    granted_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vw_users.id"))
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", "role", "scope_type", "scope_id", name="uq_vw_role_binding"),
        CheckConstraint("role in ('owner','admin','master','master_delegated','dev_team')", name="ck_vw_role_name"),
        CheckConstraint("scope_type in ('organization','community','team')", name="ck_vw_role_scope"),
        CheckConstraint("(role in ('owner','admin','master') and scope_type = 'organization' and scope_id is null) or (role = 'master_delegated' and scope_type = 'community' and scope_id is not null) or (role = 'dev_team' and scope_type = 'team' and scope_id is not null)", name="ck_vw_role_scope_matches_role"),
        ForeignKeyConstraint(["tenant_id", "user_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_role_user_membership", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "granted_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_role_granted_by_membership"),
        Index("uq_vw_org_role_binding", "tenant_id", "user_id", "role", "scope_type", unique=True,
              postgresql_where=text("scope_type = 'organization' AND scope_id IS NULL"),
              sqlite_where=text("scope_type = 'organization' AND scope_id IS NULL")),
        Index("uq_vw_single_owner_per_org", "tenant_id", unique=True,
              postgresql_where=text("role = 'owner' AND scope_type = 'organization'"),
              sqlite_where=text("role = 'owner' AND scope_type = 'organization'")),
    )


class UserSession(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "vw_user_sessions"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BootstrapState(UUIDMixin, Base):
    __tablename__ = "vw_bootstrap_state"
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vw_users.id"))


class Invitation(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_invitations"
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False)
    scope_type: Mapped[str] = mapped_column(String(20), nullable=False)
    scope_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    __table_args__ = (
        CheckConstraint("(role in ('admin','master') and scope_type = 'organization' and scope_id is null) or (role = 'master_delegated' and scope_type = 'community' and scope_id is not null) or (role = 'dev_team' and scope_type = 'team' and scope_id is not null)", name="ck_vw_invitation_role_scope"),
        ForeignKeyConstraint(["tenant_id", "created_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_invitation_creator_membership"),
    )
