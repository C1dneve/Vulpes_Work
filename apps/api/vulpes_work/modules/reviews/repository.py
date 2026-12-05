"""Persistence queries for review rounds, claims and criterion decisions."""
from __future__ import annotations

import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session

from vulpes_work.modules.reviews.models import CriterionDecision, ReviewClaim, ReviewRound
from vulpes_work.modules.work.models import AcceptanceCriterion, Assignment


class ReviewRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def review_inbox(self, tenant_id: uuid.UUID) -> list[Assignment]:
        return list(self.session.scalars(select(Assignment).where(
            Assignment.tenant_id == tenant_id, Assignment.state == "in_review",
        ).order_by(Assignment.updated_at)).all())

    def assignment(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> Assignment | None:
        return self.session.scalar(select(Assignment).where(
            Assignment.id == assignment_id, Assignment.tenant_id == tenant_id,
        ))

    def criterion(self, tenant_id: uuid.UUID, criterion_id: uuid.UUID) -> AcceptanceCriterion | None:
        return self.session.scalar(select(AcceptanceCriterion).where(
            AcceptanceCriterion.id == criterion_id, AcceptanceCriterion.tenant_id == tenant_id,
        ))

    def active_claim(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID,
                     reviewer_id: uuid.UUID | None = None) -> ReviewClaim | None:
        statement = select(ReviewClaim).where(
            ReviewClaim.tenant_id == tenant_id, ReviewClaim.assignment_id == assignment_id,
            ReviewClaim.released_at.is_(None),
        )
        if reviewer_id is not None:
            statement = statement.where(ReviewClaim.reviewer_id == reviewer_id)
        return self.session.scalar(statement)

    def active_review_round(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> ReviewRound | None:
        return self.session.scalar(select(ReviewRound).where(
            ReviewRound.tenant_id == tenant_id, ReviewRound.assignment_id == assignment_id,
            ReviewRound.completed_at.is_(None),
        ).order_by(ReviewRound.round_number.desc()))

    def review_round(self, tenant_id: uuid.UUID, round_id: uuid.UUID) -> ReviewRound | None:
        return self.session.scalar(select(ReviewRound).where(
            ReviewRound.id == round_id, ReviewRound.tenant_id == tenant_id,
        ))

    def decision(self, tenant_id: uuid.UUID, round_id: uuid.UUID,
                 criterion_id: uuid.UUID) -> CriterionDecision | None:
        return self.session.scalar(select(CriterionDecision).where(
            CriterionDecision.tenant_id == tenant_id,
            CriterionDecision.round_id == round_id,
            CriterionDecision.criterion_id == criterion_id,
        ))

    def required_criteria_ids(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> set[uuid.UUID]:
        return set(self.session.scalars(select(AcceptanceCriterion.id).where(
            AcceptanceCriterion.tenant_id == tenant_id,
            AcceptanceCriterion.assignment_id == assignment_id,
            AcceptanceCriterion.required.is_(True),
            AcceptanceCriterion.is_not_applicable.is_(False),
        )).all())

    def approved_criteria_ids(self, tenant_id: uuid.UUID, round_id: uuid.UUID) -> set[uuid.UUID]:
        return set(self.session.scalars(select(CriterionDecision.criterion_id).where(
            CriterionDecision.tenant_id == tenant_id,
            CriterionDecision.round_id == round_id,
            CriterionDecision.decision == "approved",
        )).all())

    def review_history(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> list[ReviewRound]:
        return list(self.session.scalars(select(ReviewRound).where(
            ReviewRound.tenant_id == tenant_id, ReviewRound.assignment_id == assignment_id,
        ).order_by(ReviewRound.round_number)).all())

    def decisions_for_round(self, tenant_id: uuid.UUID, round_id: uuid.UUID) -> list[CriterionDecision]:
        return list(self.session.scalars(select(CriterionDecision).where(
            CriterionDecision.tenant_id == tenant_id, CriterionDecision.round_id == round_id,
        )).all())

    def add_claim(self, claim: ReviewClaim) -> None:
        self.session.add(claim)

    def add_decision(self, decision: CriterionDecision) -> None:
        self.session.add(decision)

    def add_state_event(self, event: object) -> None:
        self.session.add(event)

    def flush(self) -> None:
        self.session.flush()
