"""Governance application services and transaction boundaries."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
import uuid

from sqlalchemy.orm import Session

from vulpes_work.core.authorization import ensure_assignment_access, ensure_can, ensure_master
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.core.authorization import can_search_project_issues, has_role
from vulpes_work.modules.governance.models import LegalHold, RetentionPolicy
from vulpes_work.modules.governance.repository import GovernanceRepository
from vulpes_work.modules.integrations.models import SyncedIssue
from vulpes_work.modules.governance.audit import audit
from vulpes_work.modules.governance.retention_service import (
    DEFAULT_RETENTION_DAYS, RETENTION_LABELS, RETENTION_RANGES,
)

RETENTION_CATEGORIES = set(DEFAULT_RETENTION_DAYS)


class GovernanceService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = GovernanceRepository(session)

    def notifications(self, tenant_id: uuid.UUID, user_id: uuid.UUID,
                      unread_only: bool = False, limit: int = 50) -> list[dict[str, object]]:
        items = self.repository.notifications_for_user(
            tenant_id, user_id, unread_only, min(max(limit, 1), 100),
        )
        grouped: dict[str, dict[str, Any]] = {}
        for item in items:
            key = item.group_key or str(item.id)
            if key not in grouped:
                grouped[key] = {
                    "group_key": key, "count": 0, "title": item.title, "body": item.body,
                    "read": item.read_at is not None, "created_at": item.created_at, "items": [],
                }
            grouped[key]["count"] += 1
            grouped[key]["items"].append({
                "id": item.id, "event_type": item.event_type,
                "resource_type": item.resource_type, "resource_id": item.resource_id,
            })
        return list(grouped.values())

    def mark_notification_read(self, tenant_id: uuid.UUID, user_id: uuid.UUID,
                               notification_id: uuid.UUID) -> dict[str, str]:
        item = self.repository.notification_for_user(tenant_id, user_id, notification_id)
        if item is None:
            raise PlatformError("not_found", "Notificação não encontrada", 404)
        item.read_at = utcnow()
        self.session.commit()
        return {"status": "read"}

    def list_audit(self, tenant_id: uuid.UUID, actor: object,
                   resource_type: str | None = None, limit: int = 100) -> list[dict[str, object]]:
        ensure_can(self.session, actor, "audit.read")
        items = self.repository.audit_events(tenant_id, resource_type, min(max(limit, 1), 500))
        return [{
            "id": event.id, "actor_id": event.actor_id, "action": event.action,
            "resource_type": event.resource_type, "resource_id": event.resource_id,
            "request_id": event.request_id, "metadata": event.metadata_json,
            "created_at": event.created_at,
        } for event in items]

    def get_retention(self, tenant_id: uuid.UUID, actor: object) -> list[dict[str, object]]:
        ensure_can(self.session, actor, "retention.manage")
        existing = {item.category: item for item in self.repository.retention_policies(tenant_id)}
        result: list[dict[str, object]] = []
        for category, default_days in sorted(DEFAULT_RETENTION_DAYS.items()):
            item = existing.get(category)
            minimum, maximum = RETENTION_RANGES[category]
            result.append({
                "category": category, "label": RETENTION_LABELS[category],
                "retention_days": item.retention_days if item else default_days,
                "default_days": default_days, "minimum_days": minimum, "maximum_days": maximum,
                "approved": bool(item and item.approved_at),
                "approved_at": item.approved_at if item else None,
            })
        return result

    def set_retention(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                      category: str, retention_days: int, request_id: str | None) -> dict[str, object]:
        if category not in RETENTION_CATEGORIES:
            raise PlatformError("invalid_retention_category", "Categoria de retenção inválida", 422)
        if not has_role(self.session, actor, {"owner"}, "organization", None):
            raise PlatformError("owner_approval_required", "Aprovação explícita do Owner é necessária para definir prazo de retenção", 403)
        minimum, maximum = RETENTION_RANGES[category]
        if not minimum <= retention_days <= maximum:
            raise PlatformError("invalid_retention_days", f"O prazo para {category} deve ficar entre {minimum} e {maximum} dias", 422,
                                {"minimum_days": minimum, "maximum_days": maximum})
        if category == "audit" and retention_days > (
            self.repository.retention_days(tenant_id, "audit_critical") or DEFAULT_RETENTION_DAYS["audit_critical"]
        ):
            raise PlatformError("critical_audit_retention_too_short", "Auditoria crítica deve ter retenção igual ou superior à auditoria comum", 422)
        if category == "audit_critical" and retention_days < (
            self.repository.retention_days(tenant_id, "audit") or DEFAULT_RETENTION_DAYS["audit"]
        ):
            raise PlatformError("critical_audit_retention_too_short", "Auditoria crítica deve ter retenção igual ou superior à auditoria comum", 422)
        item = self.repository.retention_policy(tenant_id, category)
        if item is None:
            item = RetentionPolicy(tenant_id=tenant_id, category=category, retention_days=retention_days)
            self.repository.add_retention_policy(item)
        else:
            item.retention_days = retention_days
        item.approved_by = user_id
        item.approved_at = utcnow()
        audit(self.session, tenant_id, user_id, "retention.policy_approved", "retention_policy",
              str(item.id), request_id, {"category": category, "retention_days": retention_days})
        self.session.commit()
        return {"category": item.category, "retention_days": item.retention_days, "approved": True}

    def list_legal_holds(self, tenant_id: uuid.UUID, actor: object,
                         include_released: bool = False) -> list[dict[str, object]]:
        if not has_role(self.session, actor, {"owner"}, "organization", None):
            raise PlatformError("owner_approval_required", "Somente o Owner pode consultar legal holds", 403)
        items = self.repository.legal_holds(tenant_id, include_released)
        now = utcnow()

        def aware(value: datetime) -> datetime:
            return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)

        return [{
            "id": item.id, "category": item.category, "resource_type": item.resource_type,
            "resource_id": item.resource_id, "reason": item.reason, "status": item.status,
            "starts_at": item.starts_at, "review_due_at": item.review_due_at,
            "review_overdue": item.status == "active" and aware(item.review_due_at) < aware(now),
            "approved_by": item.approved_by, "released_at": item.released_at,
        } for item in items]

    def create_legal_hold(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                          payload: object, request_id: str | None) -> dict[str, object]:
        if not has_role(self.session, actor, {"owner"}, "organization", None):
            raise PlatformError("owner_approval_required", "Somente o Owner pode aprovar um legal hold", 403)
        if payload.category not in RETENTION_CATEGORIES and payload.category != "all":
            raise PlatformError("invalid_retention_category", "Categoria de legal hold inválida", 422)
        allowed_resources = {"assignment", "evidence", "integration_connection", "organization", "audit"}
        if payload.resource_type is not None and payload.resource_type not in allowed_resources:
            raise PlatformError("invalid_legal_hold_scope", "Tipo de recurso não permitido para legal hold", 422)
        if (payload.resource_type is None) != (payload.resource_id is None):
            raise PlatformError("invalid_legal_hold_scope", "resource_type e resource_id devem ser informados juntos", 422)
        if payload.resource_type == "assignment" and payload.category not in {"assignment_content", "evidence", "all"}:
            raise PlatformError("invalid_legal_hold_scope", "Hold de atribuição deve proteger conteúdo ou evidências", 422)
        if payload.resource_type == "evidence" and payload.category not in {"evidence", "all"}:
            raise PlatformError("invalid_legal_hold_scope", "Hold de evidência deve usar a categoria evidence", 422)
        now = utcnow()
        item = LegalHold(
            tenant_id=tenant_id, category=payload.category,
            resource_type=payload.resource_type, resource_id=payload.resource_id,
            reason=payload.reason.strip(), scope_json={}, status="active",
            requested_by=user_id, approved_by=user_id,
            starts_at=now, review_due_at=now + timedelta(days=payload.review_days),
        )
        self.repository.add_legal_hold(item)
        self.session.flush()
        audit(self.session, tenant_id, user_id, "legal_hold.approved", "legal_hold", str(item.id),
              request_id, {"category": item.category, "resource_type": item.resource_type,
                           "resource_id": item.resource_id})
        self.session.commit()
        return {"id": item.id, "category": item.category, "status": item.status,
                "review_due_at": item.review_due_at}

    def release_legal_hold(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                           hold_id: uuid.UUID, request_id: str | None) -> dict[str, str]:
        if not has_role(self.session, actor, {"owner"}, "organization", None):
            raise PlatformError("owner_approval_required", "Somente o Owner pode liberar um legal hold", 403)
        item = self.repository.legal_hold(tenant_id, hold_id)
        if item is None:
            raise PlatformError("not_found", "Legal hold não encontrado", 404)
        if item.status == "released":
            return {"status": "released"}
        item.status = "released"
        item.released_at = utcnow()
        audit(self.session, tenant_id, user_id, "legal_hold.released", "legal_hold", str(item.id),
              request_id, {"category": item.category})
        self.session.commit()
        return {"status": "released"}

    def list_retention_executions(self, tenant_id: uuid.UUID, actor: object,
                                  limit: int = 50) -> list[dict[str, object]]:
        ensure_can(self.session, actor, "retention.manage")
        items = self.repository.retention_executions(tenant_id, min(max(limit, 1), 200))
        return [{
            "id": item.id, "category": item.category, "state": item.state,
            "records_examined": item.records_examined, "records_deleted": item.records_deleted,
            "records_redacted": item.records_redacted, "error_code": item.error_code,
            "started_at": item.started_at, "finished_at": item.finished_at,
        } for item in items]

    def export_organization(self, tenant_id: uuid.UUID, actor: object) -> dict[str, object]:
        ensure_can(self.session, actor, "organization.export")
        org, memberships, assignments, events = self.repository.organization_export(tenant_id)
        return {
            "organization": {"id": org.id if org else tenant_id, "name": org.name if org else None},
            "exported_at": datetime.now(timezone.utc),
            "memberships": [{"user_id": item.user_id, "status": item.status} for item in memberships],
            "assignments": [{"id": item.id, "title": item.title, "state": item.state,
                             "issue_key": item.jira_issue_key} for item in assignments],
            "audit": [{"id": item.id, "action": item.action, "resource_type": item.resource_type,
                       "resource_id": item.resource_id, "created_at": item.created_at} for item in events],
            "notice": "Exportação JSON; prazos e exclusão automática dependem da política aprovada por categoria.",
        }

    def global_search(self, tenant_id: uuid.UUID, actor: object, query: str) -> dict[str, object]:
        if not query.strip() or len(query) > 200:
            raise PlatformError("invalid_query", "Consulta de busca inválida", 422)
        assignments = self.repository.search_assignments(tenant_id, query)
        visible_assignments = []
        for assignment in assignments:
            try:
                ensure_assignment_access(self.session, actor, assignment, "assignment.read")
                visible_assignments.append({"id": assignment.id, "title": assignment.title,
                                            "issue_key": assignment.jira_issue_key, "state": assignment.state})
            except PlatformError:
                continue
        issues = self.repository.search_synced_issues(tenant_id, query)
        visible_issues = []
        projects = self.repository.tenant_projects(tenant_id)
        for issue in issues:
            for project in projects:
                if (project.jira_project_key and issue.issue_key.startswith(project.jira_project_key + "-")
                        and can_search_project_issues(self.session, actor, project)):
                    visible_issues.append({"issue_key": issue.issue_key, "summary": issue.summary,
                                           "sync_state": issue.sync_state})
                    break
        return {"assignments": visible_assignments, "jira_issues": visible_issues,
                "counts": {"assignments": len(visible_assignments), "jira_issues": len(visible_issues)}}
