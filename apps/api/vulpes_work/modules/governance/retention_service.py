from __future__ import annotations

from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy.orm import Session

from vulpes_work.core.model_mixins import utcnow
from vulpes_work.modules.governance.models import LegalHold, RetentionExecution, RetentionPolicy
from vulpes_work.modules.governance.repository import GovernanceRepository
from vulpes_work.modules.work.models import Assignment
from vulpes_work.modules.governance.audit import audit

# User-approved defaults (03/12/2026), stored separately for each Organization.
DEFAULT_RETENTION_DAYS: dict[str, int] = {
    "organization": 90,
    "assignment_content": 730,
    "evidence": 730,
    "audit": 730,
    "audit_critical": 1095,
    "operational_logs": 90,
    "integration_cache": 30,
    "integration_metadata": 180,
}
RETENTION_RANGES: dict[str, tuple[int, int]] = {
    "organization": (30, 180),
    "assignment_content": (365, 1825),
    "evidence": (365, 1095),
    "audit": (365, 1825),
    "audit_critical": (365, 1825),
    "operational_logs": (30, 180),
    "integration_cache": (1, 90),
    "integration_metadata": (30, 180),
}
RETENTION_LABELS = {
    "organization": "Dados da Organização (após encerramento)",
    "assignment_content": "Conteúdo das atribuições",
    "evidence": "Evidências e anexos",
    "audit": "Auditoria comum",
    "audit_critical": "Auditoria crítica e segurança",
    "operational_logs": "Logs operacionais (host/collector)",
    "integration_cache": "Cache de integrações após desconexão",
    "integration_metadata": "Metadados de sincronização",
}
TERMINAL_STATES = {"completed", "cancelled"}
CRITICAL_AUDIT_PREFIXES = (
    "role_binding.", "membership.", "organization.", "integration.credentials.",
    "retention.", "legal_hold.", "auth.", "security.", "export.", "deletion.",
)
REDACTED_TEXT = "[Conteúdo removido conforme política de retenção]"


def ensure_default_retention_policies(db: Session, tenant_id: uuid.UUID, owner_id: uuid.UUID) -> int:
    repository = GovernanceRepository(db)
    existing = repository.retention_policy_categories(tenant_id)
    inserted = 0
    now = utcnow()
    for category, days in DEFAULT_RETENTION_DAYS.items():
        if category in existing:
            continue
        repository.add_retention_policy(RetentionPolicy(
            tenant_id=tenant_id, category=category, retention_days=days,
            approved_by=owner_id, approved_at=now,
        ))
        inserted += 1
    if inserted:
        repository.flush()
    return inserted


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _hold_matches(
    holds: list[LegalHold], category: str, resource_type: str | None = None,
    resource_id: str | None = None, parent_assignment_id: str | None = None,
) -> bool:
    for hold in holds:
        if hold.category not in {category, "all"}:
            continue
        if hold.resource_type is None:
            return True
        if hold.resource_type == resource_type and hold.resource_id == resource_id:
            return True
        if hold.resource_type == "assignment" and hold.resource_id == parent_assignment_id:
            return True
    return False


def _policy_days(policies: dict[str, RetentionPolicy], category: str) -> int | None:
    item = policies.get(category)
    if item is None or item.approved_at is None or item.retention_days is None:
        return None
    return int(item.retention_days)


def _terminal_at(assignment: Assignment) -> datetime | None:
    if assignment.state not in TERMINAL_STATES:
        return None
    return _aware(assignment.completed_at or assignment.cancelled_at or assignment.updated_at)


def _begin_execution(repository: GovernanceRepository, tenant_id: uuid.UUID,
                     category: str, day_key: str) -> RetentionExecution | None:
    return repository.begin_retention_execution(tenant_id, category, day_key)


def run_tenant_retention(
    db: Session, tenant_id: uuid.UUID, upload_root: str, now: datetime | None = None,
) -> dict[str, dict[str, int | str]]:
    """Apply approved, tenant-specific policies once per UTC day.

    Log files and Organization teardown need infrastructure/owner lifecycle inputs and
    are reported as external gates rather than falsely marked as purged here.
    """
    repository = GovernanceRepository(db)
    instant = _aware(now) or utcnow()
    day_key = instant.date().isoformat()
    policies = {p.category: p for p in repository.retention_policies(tenant_id)}
    holds = repository.active_holds_at(tenant_id, instant)
    outcomes: dict[str, dict[str, int | str]] = {}

    for category in DEFAULT_RETENTION_DAYS:
        days = _policy_days(policies, category)
        if days is None:
            outcomes[category] = {"state": "unconfigured", "examined": 0, "deleted": 0, "redacted": 0}
            continue
        execution = _begin_execution(repository, tenant_id, category, day_key)
        if execution is None:
            outcomes[category] = {"state": "already_completed", "examined": 0, "deleted": 0, "redacted": 0}
            continue
        cutoff = instant - timedelta(days=days)
        examined = deleted = redacted = 0
        state = "succeeded"
        error_code: str | None = None

        if category == "assignment_content":
            assignments = repository.terminal_assignments(tenant_id, unredacted_only=True)
            for assignment in assignments:
                terminal_at = _terminal_at(assignment)
                if terminal_at is None or terminal_at > cutoff:
                    continue
                if _hold_matches(holds, category, "assignment", str(assignment.id)):
                    continue
                examined += 1
                assignment.title = "Atribuição encerrada (conteúdo expirado)"
                assignment.description_snapshot = None
                assignment.content_redacted_at = instant
                comments = repository.assignment_comments(tenant_id, assignment.id)
                for comment in comments:
                    comment.body = REDACTED_TEXT
                    redacted += 1
                criteria = repository.assignment_criteria(tenant_id, assignment.id)
                for criterion in criteria:
                    criterion.title = "Critério expirado"
                    criterion.markdown = REDACTED_TEXT
                    criterion.na_justification = None
                    versions = repository.criterion_versions(tenant_id, criterion.id)
                    for version in versions:
                        version.markdown = REDACTED_TEXT
                        redacted += 1
                    redacted += 1
                rounds = repository.assignment_review_rounds(tenant_id, assignment.id)
                round_ids = [item.id for item in rounds]
                if round_ids:
                    decisions = repository.criterion_decisions(tenant_id, round_ids)
                    for decision in decisions:
                        if decision.comment:
                            decision.comment = REDACTED_TEXT
                            redacted += 1
                state_events = repository.assignment_state_events(tenant_id, assignment.id)
                for event in state_events:
                    if event.justification:
                        event.justification = REDACTED_TEXT
                        redacted += 1
                notifications = repository.notifications_for_resource(
                    tenant_id, "assignment", str(assignment.id),
                )
                for notification in notifications:
                    notification.title = "Atualização de atribuição expirada"
                    notification.body = REDACTED_TEXT[:500]
                    redacted += 1
                redacted += 1

        elif category == "evidence":
            assignments = repository.terminal_assignments(tenant_id)
            terminal_by_id = {a.id: _terminal_at(a) for a in assignments}
            evidence_items = repository.evidence_for_tenant(tenant_id)
            for evidence in evidence_items:
                terminal_at = terminal_by_id.get(evidence.assignment_id)
                if terminal_at is None or terminal_at > cutoff:
                    continue
                if _hold_matches(holds, category, "evidence", str(evidence.id), str(evidence.assignment_id)):
                    continue
                examined += 1
                if evidence.kind == "file" and evidence.storage_key:
                    try:
                        from vulpes_work.services.file_security import resolve_storage_path
                        target = resolve_storage_path(upload_root, evidence.storage_key)
                        if target.exists():
                            target.unlink()
                    except (ValueError, OSError):
                        state = "partial_failure"
                        error_code = "evidence_storage_delete_failed"
                        continue
                scan_job = repository.outbox_by_idempotency_key(
                    tenant_id, f"evidence-scan:{evidence.id}",
                )
                if scan_job is not None and scan_job.state != "processing":
                    repository.delete(scan_job)
                repository.delete(evidence)
                deleted += 1

        elif category in {"audit", "audit_critical"}:
            events = repository.audit_events_for_retention(tenant_id)
            for event in events:
                is_critical = event.action.startswith(CRITICAL_AUDIT_PREFIXES)
                if (category == "audit_critical") != is_critical:
                    continue
                if _aware(event.created_at) is None or _aware(event.created_at) > cutoff:
                    continue
                if _hold_matches(holds, category, "audit", str(event.id)):
                    continue
                examined += 1
                repository.delete(event)
                deleted += 1

        elif category == "integration_cache":
            connections = repository.disabled_integrations(tenant_id)
            for connection in connections:
                disabled_at = _aware(connection.disabled_at)
                if disabled_at is None or disabled_at > cutoff:
                    continue
                if _hold_matches(holds, category, "integration_connection", str(connection.id)):
                    continue
                cached = repository.synced_issues_for_connection(tenant_id, connection.id)
                for issue in cached:
                    examined += 1
                    # Assignment rows keep a FK to the imported issue identity. If an
                    # assignment already references it, preserve only the minimum key
                    # tombstone and erase all imported issue content; orphan cache rows
                    # can be deleted completely.
                    referenced = repository.assignment_references_synced_issue(
                        tenant_id, connection.id, issue.instance_id, issue.issue_id,
                    )
                    if referenced:
                        issue.summary = "Issue expirada (cache removido)"
                        issue.description = None
                        issue.status = None
                        issue.raw_metadata = {}
                        issue.sync_state = "expired"
                        redacted += 1
                    else:
                        repository.delete(issue)
                        deleted += 1

        elif category == "integration_metadata":
            runs = repository.completed_sync_runs(tenant_id)
            for run in runs:
                if _aware(run.created_at) is not None and _aware(run.created_at) <= cutoff:
                    if _hold_matches(holds, category, "integration_connection", str(run.connection_id)):
                        continue
                    examined += 1
                    repository.delete(run)
                    deleted += 1
            jobs = repository.completed_outbox_jobs(tenant_id)
            for job in jobs:
                if _aware(job.created_at) is not None and _aware(job.created_at) <= cutoff:
                    examined += 1
                    repository.delete(job)
                    deleted += 1

        elif category == "organization":
            # The current organization lifecycle has no deactivation/export workflow.
            state = "partial_failure"
            error_code = "organization_deactivation_workflow_pending"
        elif category == "operational_logs":
            # Application logs are external to PostgreSQL and must be retained by a host log collector.
            state = "partial_failure"
            error_code = "host_log_retention_policy_pending"

        execution.records_examined = examined
        execution.records_deleted = deleted
        execution.records_redacted = redacted
        execution.state = state
        execution.error_code = error_code
        execution.finished_at = instant
        outcomes[category] = {"state": state, "examined": examined, "deleted": deleted, "redacted": redacted}

    audit(db, tenant_id, None, "retention.daily_run.completed", "retention", day_key, None,
          {"categories": {key: value["state"] for key, value in outcomes.items()}})
    repository.flush()
    return outcomes
