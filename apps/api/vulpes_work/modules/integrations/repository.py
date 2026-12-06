"""Persistence queries for third-party integration records and local caches."""
from __future__ import annotations

import uuid
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from vulpes_work.modules.integrations.models import IntegrationConnection, SyncRun, SyncedIssue
from vulpes_work.modules.work.models import AcceptanceCriterion, Assignment
from vulpes_work.modules.workspace.models import Project


class IntegrationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def connections(self, tenant_id: uuid.UUID) -> list[IntegrationConnection]:
        return list(self.session.scalars(select(IntegrationConnection).where(
            IntegrationConnection.tenant_id == tenant_id,
        ).order_by(IntegrationConnection.provider)).all())

    def connection(self, tenant_id: uuid.UUID, connection_id: uuid.UUID) -> IntegrationConnection | None:
        return self.session.scalar(select(IntegrationConnection).where(
            IntegrationConnection.id == connection_id,
            IntegrationConnection.tenant_id == tenant_id,
        ))

    def recent_sync_runs(self, tenant_id: uuid.UUID, connection_id: uuid.UUID,
                         limit: int = 10) -> list[SyncRun]:
        return list(self.session.scalars(select(SyncRun).where(
            SyncRun.tenant_id == tenant_id, SyncRun.connection_id == connection_id,
        ).order_by(SyncRun.created_at.desc()).limit(limit)).all())

    def projects(self, tenant_id: uuid.UUID) -> list[Project]:
        return list(self.session.scalars(select(Project).where(Project.tenant_id == tenant_id)).all())

    def search_issues(self, tenant_id: uuid.UUID, query: str,
                      project_keys: list[str]) -> list[SyncedIssue]:
        statement = select(SyncedIssue).where(
            SyncedIssue.tenant_id == tenant_id,
            SyncedIssue.summary.ilike(f"%{query}%") | SyncedIssue.issue_key.ilike(f"%{query}%"),
        )
        if not project_keys:
            return []
        statement = statement.where(or_(*(
            SyncedIssue.issue_key.startswith(f"{key}-", autoescape=True) for key in project_keys
        )))
        return list(self.session.scalars(
            statement.order_by(SyncedIssue.updated_at.desc()).limit(25)
        ).all())

    def assignment(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> Assignment | None:
        return self.session.scalar(select(Assignment).where(
            Assignment.id == assignment_id, Assignment.tenant_id == tenant_id,
        ))

    def criterion(self, tenant_id: uuid.UUID, criterion_id: uuid.UUID) -> AcceptanceCriterion | None:
        return self.session.scalar(select(AcceptanceCriterion).where(
            AcceptanceCriterion.id == criterion_id, AcceptanceCriterion.tenant_id == tenant_id,
        ))

    def add_connection(self, item: IntegrationConnection) -> None:
        self.session.add(item)

    def add_sync_run(self, item: SyncRun) -> None:
        self.session.add(item)

    def add_evidence(self, item: object) -> None:
        self.session.add(item)

    def flush(self) -> None:
        self.session.flush()

    def enabled_jira_connections(self, tenant_id: uuid.UUID) -> list[IntegrationConnection]:
        return list(self.session.scalars(select(IntegrationConnection).where(
            IntegrationConnection.tenant_id == tenant_id,
            IntegrationConnection.provider == "jira",
            IntegrationConnection.enabled.is_(True),
        )).all())

    def has_active_sync_run(self, tenant_id: uuid.UUID, connection_id: uuid.UUID) -> bool:
        return self.session.scalar(select(SyncRun.id).where(
            SyncRun.tenant_id == tenant_id, SyncRun.connection_id == connection_id,
            SyncRun.status.in_(["queued", "running", "retrying"]),
        ).limit(1)) is not None

    def all_synced_issues(self, tenant_id: uuid.UUID, connection_id: uuid.UUID) -> list[SyncedIssue]:
        return list(self.session.scalars(select(SyncedIssue).where(
            SyncedIssue.tenant_id == tenant_id, SyncedIssue.connection_id == connection_id,
        )).all())

    def synced_issue_by_identity(self, tenant_id: uuid.UUID, connection_id: uuid.UUID,
                                 instance_id: str, issue_id: str) -> SyncedIssue | None:
        return self.session.scalar(select(SyncedIssue).where(
            SyncedIssue.tenant_id == tenant_id, SyncedIssue.connection_id == connection_id,
            SyncedIssue.instance_id == instance_id, SyncedIssue.issue_id == issue_id,
        ))

    def active_projects_with_jira_key(self, tenant_id: uuid.UUID) -> list[Project]:
        return list(self.session.scalars(select(Project).where(
            Project.tenant_id == tenant_id, Project.is_active.is_(True),
            Project.jira_project_key.is_not(None),
        )).all())

    def synced_issue_add(self, item: SyncedIssue) -> None:
        self.session.add(item)

    def sync_run(self, tenant_id: uuid.UUID, sync_run_id: uuid.UUID) -> SyncRun | None:
        return self.session.scalar(select(SyncRun).where(
            SyncRun.id == sync_run_id, SyncRun.tenant_id == tenant_id,
        ))
