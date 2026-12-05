"""Persistence queries for governance resources."""
from __future__ import annotations

import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session

from vulpes_work.core.model_mixins import utcnow

from vulpes_work.modules.governance.models import (
    AuditEvent, LegalHold, Notification, RetentionExecution, RetentionPolicy,
)
from vulpes_work.modules.identity.models import Organization, OrganizationMembership
from vulpes_work.modules.integrations.models import SyncedIssue
from vulpes_work.modules.work.models import Assignment
from vulpes_work.modules.workspace.models import Project


class GovernanceRepository:
    """Tenant-scoped persistence operations used by governance use cases."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def notifications_for_user(self, tenant_id: uuid.UUID, user_id: uuid.UUID,
                               unread_only: bool, limit: int) -> list[Notification]:
        statement = select(Notification).where(
            Notification.tenant_id == tenant_id, Notification.user_id == user_id,
        )
        if unread_only:
            statement = statement.where(Notification.read_at.is_(None))
        return list(self.session.scalars(
            statement.order_by(Notification.created_at.desc()).limit(limit)
        ).all())

    def notification_for_user(self, tenant_id: uuid.UUID, user_id: uuid.UUID,
                              notification_id: uuid.UUID) -> Notification | None:
        return self.session.scalar(select(Notification).where(
            Notification.id == notification_id, Notification.tenant_id == tenant_id,
            Notification.user_id == user_id,
        ))

    def audit_events(self, tenant_id: uuid.UUID, resource_type: str | None,
                     limit: int) -> list[AuditEvent]:
        statement = select(AuditEvent).where(AuditEvent.tenant_id == tenant_id)
        if resource_type:
            statement = statement.where(AuditEvent.resource_type == resource_type)
        return list(self.session.scalars(
            statement.order_by(AuditEvent.created_at.desc()).limit(limit)
        ).all())

    def retention_policies(self, tenant_id: uuid.UUID) -> list[RetentionPolicy]:
        return list(self.session.scalars(select(RetentionPolicy).where(
            RetentionPolicy.tenant_id == tenant_id,
        )).all())

    def retention_days(self, tenant_id: uuid.UUID, category: str) -> int | None:
        return self.session.scalar(select(RetentionPolicy.retention_days).where(
            RetentionPolicy.tenant_id == tenant_id, RetentionPolicy.category == category,
        ))

    def retention_policy(self, tenant_id: uuid.UUID, category: str) -> RetentionPolicy | None:
        return self.session.scalar(select(RetentionPolicy).where(
            RetentionPolicy.tenant_id == tenant_id, RetentionPolicy.category == category,
        ))

    def add_retention_policy(self, policy: RetentionPolicy) -> None:
        self.session.add(policy)

    def legal_holds(self, tenant_id: uuid.UUID, include_released: bool) -> list[LegalHold]:
        statement = select(LegalHold).where(LegalHold.tenant_id == tenant_id)
        if not include_released:
            statement = statement.where(LegalHold.status == "active")
        return list(self.session.scalars(
            statement.order_by(LegalHold.created_at.desc()).limit(200)
        ).all())

    def legal_hold(self, tenant_id: uuid.UUID, hold_id: uuid.UUID) -> LegalHold | None:
        return self.session.scalar(select(LegalHold).where(
            LegalHold.id == hold_id, LegalHold.tenant_id == tenant_id,
        ))

    def add_legal_hold(self, hold: LegalHold) -> None:
        self.session.add(hold)

    def retention_executions(self, tenant_id: uuid.UUID, limit: int) -> list[RetentionExecution]:
        return list(self.session.scalars(select(RetentionExecution).where(
            RetentionExecution.tenant_id == tenant_id,
        ).order_by(RetentionExecution.created_at.desc()).limit(limit)).all())

    def organization_export(self, tenant_id: uuid.UUID) -> tuple[
        Organization | None, list[OrganizationMembership], list[Assignment], list[AuditEvent]
    ]:
        organization = self.session.get(Organization, tenant_id)
        memberships = list(self.session.scalars(select(OrganizationMembership).where(
            OrganizationMembership.tenant_id == tenant_id,
        )).all())
        assignments = list(self.session.scalars(select(Assignment).where(
            Assignment.tenant_id == tenant_id,
        )).all())
        events = list(self.session.scalars(select(AuditEvent).where(
            AuditEvent.tenant_id == tenant_id,
        ).order_by(AuditEvent.created_at)).all())
        return organization, memberships, assignments, events

    def search_assignments(self, tenant_id: uuid.UUID, query: str) -> list[Assignment]:
        return list(self.session.scalars(select(Assignment).where(
            Assignment.tenant_id == tenant_id,
            Assignment.title.ilike(f"%{query}%") | Assignment.jira_issue_key.ilike(f"%{query}%"),
        ).limit(100)).all())

    def search_synced_issues(self, tenant_id: uuid.UUID, query: str) -> list[SyncedIssue]:
        return list(self.session.scalars(select(SyncedIssue).where(
            SyncedIssue.tenant_id == tenant_id,
            SyncedIssue.summary.ilike(f"%{query}%") | SyncedIssue.issue_key.ilike(f"%{query}%"),
        ).limit(100)).all())

    def tenant_projects(self, tenant_id: uuid.UUID) -> list[Project]:
        return list(self.session.scalars(select(Project).where(Project.tenant_id == tenant_id)).all())

    # Retention execution queries. These methods keep the multi-module data graph
    # behind the governance repository while the service owns policy decisions.
    def retention_policy_categories(self, tenant_id: uuid.UUID) -> set[str]:
        return {item.category for item in self.retention_policies(tenant_id)}

    def active_holds_at(self, tenant_id: uuid.UUID, instant) -> list[LegalHold]:
        return list(self.session.scalars(select(LegalHold).where(
            LegalHold.tenant_id == tenant_id, LegalHold.status == "active",
            LegalHold.starts_at <= instant,
        )).all())

    def begin_retention_execution(self, tenant_id: uuid.UUID, category: str,
                                  day_key: str) -> RetentionExecution | None:
        key = f"daily:{category}:{day_key}"
        item = self.session.scalar(select(RetentionExecution).where(
            RetentionExecution.tenant_id == tenant_id,
            RetentionExecution.idempotency_key == key,
        ))
        if item and item.state == "succeeded":
            return None
        if item is None:
            item = RetentionExecution(
                tenant_id=tenant_id, category=category, idempotency_key=key,
                state="running", started_at=utcnow(),
            )
            self.session.add(item)
        else:
            item.state = "running"
            item.error_code = None
            item.records_examined = 0
            item.records_deleted = 0
            item.records_redacted = 0
            item.started_at = utcnow()
            item.finished_at = None
        self.session.flush()
        return item

    def terminal_assignments(self, tenant_id: uuid.UUID, unredacted_only: bool = False) -> list[Assignment]:
        from vulpes_work.modules.work.models import Assignment
        statement = select(Assignment).where(
            Assignment.tenant_id == tenant_id,
            Assignment.state.in_(["completed", "cancelled"]),
        )
        if unredacted_only:
            statement = statement.where(Assignment.content_redacted_at.is_(None))
        return list(self.session.scalars(statement).all())

    def assignment_comments(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> list:
        from vulpes_work.modules.work.models import AssignmentComment
        return list(self.session.scalars(select(AssignmentComment).where(
            AssignmentComment.tenant_id == tenant_id,
            AssignmentComment.assignment_id == assignment_id,
        )).all())

    def assignment_criteria(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> list:
        from vulpes_work.modules.work.models import AcceptanceCriterion
        return list(self.session.scalars(select(AcceptanceCriterion).where(
            AcceptanceCriterion.tenant_id == tenant_id,
            AcceptanceCriterion.assignment_id == assignment_id,
        )).all())

    def criterion_versions(self, tenant_id: uuid.UUID, criterion_id: uuid.UUID) -> list:
        from vulpes_work.modules.work.models import CriterionVersion
        return list(self.session.scalars(select(CriterionVersion).where(
            CriterionVersion.tenant_id == tenant_id,
            CriterionVersion.criterion_id == criterion_id,
        )).all())

    def assignment_review_rounds(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> list:
        from vulpes_work.modules.reviews.models import ReviewRound
        return list(self.session.scalars(select(ReviewRound).where(
            ReviewRound.tenant_id == tenant_id, ReviewRound.assignment_id == assignment_id,
        )).all())

    def criterion_decisions(self, tenant_id: uuid.UUID, round_ids: list[uuid.UUID]) -> list:
        from vulpes_work.modules.reviews.models import CriterionDecision
        if not round_ids:
            return []
        return list(self.session.scalars(select(CriterionDecision).where(
            CriterionDecision.tenant_id == tenant_id, CriterionDecision.round_id.in_(round_ids),
        )).all())

    def assignment_state_events(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> list:
        from vulpes_work.modules.work.models import AssignmentStateEvent
        return list(self.session.scalars(select(AssignmentStateEvent).where(
            AssignmentStateEvent.tenant_id == tenant_id,
            AssignmentStateEvent.assignment_id == assignment_id,
        )).all())

    def notifications_for_resource(self, tenant_id: uuid.UUID, resource_type: str,
                                   resource_id: str) -> list[Notification]:
        return list(self.session.scalars(select(Notification).where(
            Notification.tenant_id == tenant_id, Notification.resource_type == resource_type,
            Notification.resource_id == resource_id,
        )).all())

    def evidence_for_tenant(self, tenant_id: uuid.UUID) -> list:
        from vulpes_work.modules.work.models import Evidence
        return list(self.session.scalars(select(Evidence).where(Evidence.tenant_id == tenant_id)).all())

    def outbox_by_idempotency_key(self, tenant_id: uuid.UUID, key: str):
        from vulpes_work.modules.system.models import OutboxJob
        return self.session.scalar(select(OutboxJob).where(
            OutboxJob.tenant_id == tenant_id, OutboxJob.idempotency_key == key,
        ))

    def audit_events_for_retention(self, tenant_id: uuid.UUID) -> list[AuditEvent]:
        return list(self.session.scalars(select(AuditEvent).where(AuditEvent.tenant_id == tenant_id)).all())

    def disabled_integrations(self, tenant_id: uuid.UUID):
        from vulpes_work.modules.integrations.models import IntegrationConnection
        return list(self.session.scalars(select(IntegrationConnection).where(
            IntegrationConnection.tenant_id == tenant_id, IntegrationConnection.enabled.is_(False),
        )).all())

    def synced_issues_for_connection(self, tenant_id: uuid.UUID, connection_id: uuid.UUID):
        from vulpes_work.modules.integrations.models import SyncedIssue
        return list(self.session.scalars(select(SyncedIssue).where(
            SyncedIssue.tenant_id == tenant_id, SyncedIssue.connection_id == connection_id,
        )).all())

    def assignment_references_synced_issue(self, tenant_id: uuid.UUID, connection_id: uuid.UUID,
                                           instance_id: str, issue_id: str) -> bool:
        from vulpes_work.modules.work.models import Assignment
        return self.session.scalar(select(Assignment.id).where(
            Assignment.tenant_id == tenant_id, Assignment.jira_connection_id == connection_id,
            Assignment.jira_instance_id == instance_id, Assignment.jira_issue_id == issue_id,
        ).limit(1)) is not None

    def completed_sync_runs(self, tenant_id: uuid.UUID) -> list:
        from vulpes_work.modules.integrations.models import SyncRun
        return list(self.session.scalars(select(SyncRun).where(
            SyncRun.tenant_id == tenant_id, SyncRun.status.in_(["succeeded", "failed"]),
        )).all())

    def completed_outbox_jobs(self, tenant_id: uuid.UUID) -> list:
        from vulpes_work.modules.system.models import OutboxJob
        return list(self.session.scalars(select(OutboxJob).where(
            OutboxJob.tenant_id == tenant_id, OutboxJob.state.in_(["succeeded", "dead"]),
        )).all())

    def delete(self, item: object) -> None:
        self.session.delete(item)

    def flush(self) -> None:
        self.session.flush()

    def add_audit_event(self, item: AuditEvent) -> None:
        self.session.add(item)

    def add_notification(self, item: Notification) -> None:
        self.session.add(item)
