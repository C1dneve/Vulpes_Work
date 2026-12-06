from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, JSON, LargeBinary, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from vulpes_work.core.db import Base
from vulpes_work.core.model_mixins import TenantMixin, TimestampMixin, UUIDMixin, utcnow


class ReviewRound(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_review_rounds"
    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_assignments.id", ondelete="CASCADE"), nullable=False)
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_vw_review_round_tenant_id"),
        UniqueConstraint("tenant_id", "assignment_id", "round_number", name="uq_vw_review_round"),
        ForeignKeyConstraint(["tenant_id", "assignment_id"], ["vw_assignments.tenant_id", "vw_assignments.id"], name="fk_vw_review_round_assignment", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "submitted_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_review_round_submitter"),
    )


class ReviewClaim(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_review_claims"
    assignment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_assignments.id", ondelete="CASCADE"), nullable=False)
    round_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_review_rounds.id", ondelete="CASCADE"), nullable=False)
    reviewer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    claimed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        Index("uq_vw_active_review_claim", "tenant_id", "assignment_id", unique=True, postgresql_where=text("released_at IS NULL"), sqlite_where=text("released_at IS NULL")),
        ForeignKeyConstraint(["tenant_id", "assignment_id"], ["vw_assignments.tenant_id", "vw_assignments.id"], name="fk_vw_review_claim_assignment", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "round_id"], ["vw_review_rounds.tenant_id", "vw_review_rounds.id"], name="fk_vw_review_claim_round", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "reviewer_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_review_claim_reviewer"),
    )


class CriterionDecision(UUIDMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "vw_criterion_decisions"
    round_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_review_rounds.id", ondelete="CASCADE"), nullable=False)
    criterion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_acceptance_criteria.id"), nullable=False)
    reviewer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vw_users.id"), nullable=False)
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        UniqueConstraint("tenant_id", "round_id", "criterion_id", name="uq_vw_criterion_decision_round_criterion"),
        CheckConstraint("decision in ('approved','changes_requested')", name="ck_vw_criterion_decision_value"),
        ForeignKeyConstraint(["tenant_id", "round_id"], ["vw_review_rounds.tenant_id", "vw_review_rounds.id"], name="fk_vw_criterion_decision_round", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "criterion_id"], ["vw_acceptance_criteria.tenant_id", "vw_acceptance_criteria.id"], name="fk_vw_criterion_decision_criterion", ondelete="CASCADE"),
        ForeignKeyConstraint(["tenant_id", "reviewer_id"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_criterion_decision_reviewer"),
    )
