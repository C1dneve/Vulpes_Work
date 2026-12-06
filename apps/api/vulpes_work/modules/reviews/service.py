"""Review workflow application services and transactional use cases."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import uuid
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from vulpes_work.core.authorization import ensure_assignment_access, ensure_can, ensure_master
from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.domain.workflow import complete_after_external_confirmation
from vulpes_work.modules.reviews.models import CriterionDecision, ReviewClaim
from vulpes_work.modules.reviews.repository import ReviewRepository
from vulpes_work.modules.work.models import AssignmentStateEvent
from vulpes_work.modules.governance.audit import audit, notify
from vulpes_work.modules.system.repository import SystemRepository


class ReviewService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = ReviewRepository(session)

    def review_inbox(self, tenant_id: uuid.UUID, actor: object) -> list[dict[str, object]]:
        result = []
        for item in self.repository.review_inbox(tenant_id):
            try:
                ensure_master(self.session, actor, item.community_id)
            except PlatformError:
                continue
            active = self.repository.active_claim(tenant_id, item.id)
            result.append({
                "assignment_id": item.id, "title": item.title, "issue_key": item.jira_issue_key,
                "team_id": item.team_id, "state": item.state,
                "claimed_by": active.reviewer_id if active else None,
                "claim_expires_at": active.expires_at if active else None,
            })
        return result

    def claim_review(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                     assignment_id: uuid.UUID, request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        if assignment is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_master(self.session, actor, assignment.community_id)
        if assignment.state != "in_review":
            raise PlatformError("not_in_review", "Atribuição não está na fila de revisão", 409)
        now = utcnow()
        claim = self.repository.active_claim(tenant_id, assignment.id)
        if claim is not None:
            expires = claim.expires_at if claim.expires_at and claim.expires_at.tzinfo else (
                claim.expires_at.replace(tzinfo=timezone.utc) if claim.expires_at else None
            )
            if expires is None or expires > now:
                raise PlatformError("review_already_claimed", "Atribuição já está sendo revisada por outro Master", 409)
            claim.released_at = now
            self.repository.flush()
        review_round = self.repository.active_review_round(tenant_id, assignment.id)
        if review_round is None:
            raise PlatformError("review_round_missing", "Rodada de revisão ativa não encontrada", 409)
        new_claim = ReviewClaim(
            tenant_id=tenant_id, assignment_id=assignment.id, round_id=review_round.id,
            reviewer_id=user_id, claimed_at=now, expires_at=now + timedelta(hours=2),
        )
        self.repository.add_claim(new_claim)
        audit(self.session, tenant_id, user_id, "review.claimed", "assignment", str(assignment.id),
              request_id, {"round": review_round.round_number})
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("review_claim_conflict", "Outra revisão assumiu a atribuição simultaneamente", 409) from exc
        return {"claim_id": new_claim.id, "assignment_id": assignment.id,
                "round_id": review_round.id, "reviewer_id": user_id,
                "expires_at": new_claim.expires_at}

    def decide_criterion(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                         assignment_id: uuid.UUID, criterion_id: uuid.UUID, decision_value: str,
                         comment: str | None, request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        criterion = self.repository.criterion(tenant_id, criterion_id)
        if assignment is None or criterion is None or criterion.assignment_id != assignment.id:
            raise PlatformError("not_found", "Atribuição ou critério não encontrado", 404)
        ensure_master(self.session, actor, assignment.community_id)
        if assignment.state != "in_review":
            raise PlatformError("not_in_review", "Atribuição não está em revisão", 409)
        claim = self.repository.active_claim(tenant_id, assignment.id, user_id)
        if claim is None:
            raise PlatformError("review_claim_required", "Master precisa assumir a revisão antes de decidir", 409)
        expires = claim.expires_at if claim.expires_at and claim.expires_at.tzinfo else (
            claim.expires_at.replace(tzinfo=timezone.utc) if claim.expires_at else None
        )
        if expires and expires <= datetime.now(timezone.utc):
            raise PlatformError("review_claim_expired", "Claim de revisão expirou; assuma novamente", 409)
        decision = self.repository.decision(tenant_id, claim.round_id, criterion.id)
        if decision is None:
            decision = CriterionDecision(
                tenant_id=tenant_id, round_id=claim.round_id, criterion_id=criterion.id,
                reviewer_id=user_id, decision=decision_value, comment=comment,
            )
            self.repository.add_decision(decision)
        else:
            decision.decision = decision_value
            decision.comment = comment
        # The session factory deliberately disables autoflush; persist before checking all approvals.
        self.repository.flush()
        audit(self.session, tenant_id, user_id, "review.criterion_decided", "criterion", str(criterion.id),
              request_id, {"decision": decision_value, "round_id": str(claim.round_id)})
        if decision_value == "changes_requested":
            previous = assignment.state
            assignment.state = "changes_requested"
            claim.released_at = utcnow()
            review_round = self.repository.review_round(tenant_id, claim.round_id)
            if review_round is not None:
                review_round.completed_at = utcnow()
            self.repository.add_state_event(AssignmentStateEvent(
                tenant_id=tenant_id, assignment_id=assignment.id, actor_id=user_id,
                from_state=previous, to_state="changes_requested", justification=comment,
            ))
            if assignment.responsible_user_id:
                notify(self.session, tenant_id, assignment.responsible_user_id,
                       "review.changes_requested", "Ajustes solicitados",
                       comment or "Consulte a revisão", "assignment", str(assignment.id),
                       f"review:{assignment.id}")
            self.session.commit()
            return {"assignment_id": assignment.id, "state": assignment.state, "round_completed": True}

        required_ids = self.repository.required_criteria_ids(tenant_id, assignment.id)
        approved_ids = self.repository.approved_criteria_ids(tenant_id, claim.round_id)
        if required_ids.issubset(approved_ids):
            if not get_settings().fake_integrations:
                raise PlatformError("integration_adapter_unavailable", "Nenhum adaptador Jira real está configurado; confirmação externa indisponível", 503)
            previous = assignment.state
            assignment.state = "approved"
            review_round = self.repository.review_round(tenant_id, claim.round_id)
            if review_round is not None:
                review_round.completed_at = utcnow()
            claim.released_at = utcnow()
            self.repository.add_state_event(AssignmentStateEvent(
                tenant_id=tenant_id, assignment_id=assignment.id, actor_id=user_id,
                from_state=previous, to_state="approved",
                justification="Todos os critérios obrigatórios aprovados",
            ))
            SystemRepository(self.session).enqueue_job(tenant_id, "jira.transition",
                    f"jira-transition:{assignment.id}:{claim.round_id}",
                    {"assignment_id": str(assignment.id), "connection_id": str(assignment.jira_connection_id),
                     "instance_id": assignment.jira_instance_id, "issue_id": assignment.jira_issue_id,
                     "target_status": "Done", "review_round_id": str(claim.round_id)})
            if assignment.responsible_user_id:
                notify(self.session, tenant_id, assignment.responsible_user_id,
                       "review.approved", "Entrega aprovada", "Aguardando confirmação do Jira",
                       "assignment", str(assignment.id), f"review:{assignment.id}")
        self.session.commit()
        return {"assignment_id": assignment.id, "state": assignment.state,
                "all_required_approved": assignment.state == "approved"}

    def review_history(self, tenant_id: uuid.UUID, actor: object,
                       assignment_id: uuid.UUID) -> list[dict[str, object]]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        if assignment is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, assignment, "assignment.read")
        result = []
        for review_round in self.repository.review_history(tenant_id, assignment.id):
            decisions = self.repository.decisions_for_round(tenant_id, review_round.id)
            result.append({
                "id": review_round.id, "round": review_round.round_number,
                "submitted_at": review_round.submitted_at, "completed_at": review_round.completed_at,
                "submitted_by": review_round.submitted_by,
                "decisions": [{"criterion_id": item.criterion_id, "reviewer_id": item.reviewer_id,
                               "decision": item.decision, "comment": item.comment} for item in decisions],
            })
        return result
