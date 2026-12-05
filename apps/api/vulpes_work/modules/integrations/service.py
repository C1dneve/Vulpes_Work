"""Application services for integration configuration, sync requests and evidence."""
from __future__ import annotations

import json
import uuid
from sqlalchemy.orm import Session

from vulpes_work.core.authorization import ensure_assignment_access, ensure_can, ensure_master
from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.core.security import CredentialCipher
from vulpes_work.core.authorization import can_search_project_issues
from vulpes_work.modules.integrations.adapters.fakes import FakeGitHubGateway, FakeJiraGateway
from vulpes_work.modules.integrations.models import IntegrationConnection, SyncRun, SyncedIssue
from vulpes_work.modules.work.models import Evidence
from vulpes_work.modules.integrations.repository import IntegrationRepository
from vulpes_work.modules.governance.audit import audit
from vulpes_work.modules.system.repository import SystemRepository


class IntegrationService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = IntegrationRepository(session)

    @staticmethod
    def _require_fake_integrations() -> None:
        if not get_settings().fake_integrations:
            raise PlatformError(
                "integration_adapter_unavailable",
                "Nenhum adaptador real está configurado; integrações simuladas estão desabilitadas neste ambiente",
                503,
            )

    @classmethod
    def jira_fake(cls) -> FakeJiraGateway:
        cls._require_fake_integrations()
        return FakeJiraGateway()

    @classmethod
    def github_fake(cls) -> FakeGitHubGateway:
        cls._require_fake_integrations()
        return FakeGitHubGateway()

    def list_integrations(self, tenant_id: uuid.UUID, actor: object) -> list[dict[str, object]]:
        ensure_can(self.session, actor, "integration.manage")
        return [{
            "id": item.id, "provider": item.provider, "display_name": item.display_name,
            "base_url": item.base_url, "enabled": item.enabled, "status": item.connection_status,
            "last_sync_at": item.last_sync_at, "disabled_at": item.disabled_at,
            "credential_configured": bool(item.encrypted_credentials),
        } for item in self.repository.connections(tenant_id)]

    def create_integration(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                           payload: object, request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "integration.manage")
        settings = get_settings()
        encrypted = None
        if payload.credentials is not None:
            try:
                encrypted = CredentialCipher().encrypt(
                    json.dumps(payload.credentials, sort_keys=True, separators=(",", ":"))
                )
            except ValueError as exc:
                raise PlatformError("credential_encryption_unavailable", "Chave externa de criptografia não configurada ou inválida", 503) from exc
        item = IntegrationConnection(
            tenant_id=tenant_id, provider=payload.provider, display_name=payload.display_name,
            base_url=payload.base_url,
            external_instance_id=payload.external_instance_id or (
                f"fake-{payload.provider}-instance" if settings.fake_integrations else None
            ),
            connection_status="fake" if settings.fake_integrations else "not_configured",
            enabled=True, encrypted_credentials=encrypted,
        )
        self.repository.add_connection(item)
        audit(self.session, tenant_id, user_id, "integration.created", "integration", str(item.id),
              request_id, {"provider": payload.provider, "mode": "fake" if settings.fake_integrations else "not_configured"})
        self.session.commit()
        return {"id": item.id, "provider": item.provider, "display_name": item.display_name,
                "status": item.connection_status, "credential_configured": bool(item.encrypted_credentials)}

    def set_credentials(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                        connection_id: uuid.UUID, credentials: dict[str, object],
                        request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "integration.manage")
        connection = self.repository.connection(tenant_id, connection_id)
        if connection is None:
            raise PlatformError("not_found", "Integração não encontrada", 404)
        try:
            connection.encrypted_credentials = CredentialCipher().encrypt(
                json.dumps(credentials, sort_keys=True, separators=(",", ":"))
            )
        except ValueError as exc:
            raise PlatformError("credential_encryption_unavailable", "Chave externa de criptografia não configurada ou inválida", 503) from exc
        audit(self.session, tenant_id, user_id, "integration.credentials.updated", "integration",
              str(connection.id), request_id, {"provider": connection.provider, "secret_values_logged": False})
        self.session.commit()
        return {"id": connection.id, "credential_configured": True, "secret_values_returned": False}

    def rotate_credentials(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                           connection_id: uuid.UUID, request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "integration.manage")
        connection = self.repository.connection(tenant_id, connection_id)
        if connection is None:
            raise PlatformError("not_found", "Integração não encontrada", 404)
        if not connection.encrypted_credentials:
            raise PlatformError("credentials_missing", "Integração não possui credenciais armazenadas", 409)
        try:
            connection.encrypted_credentials = CredentialCipher().rotate(connection.encrypted_credentials)
        except ValueError as exc:
            raise PlatformError("credential_rotation_unavailable", str(exc), 409) from exc
        audit(self.session, tenant_id, user_id, "integration.credentials.rotated", "integration",
              str(connection.id), request_id, {"provider": connection.provider, "key_values_logged": False})
        self.session.commit()
        return {"id": connection.id, "credential_configured": True, "rotated": True}

    def revoke_credentials(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                           connection_id: uuid.UUID, request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "integration.manage")
        connection = self.repository.connection(tenant_id, connection_id)
        if connection is None:
            raise PlatformError("not_found", "Integração não encontrada", 404)
        connection.encrypted_credentials = None
        audit(self.session, tenant_id, user_id, "integration.credentials.revoked", "integration",
              str(connection.id), request_id, {"provider": connection.provider})
        self.session.commit()
        return {"id": connection.id, "credential_configured": False, "revoked": True}

    def disable(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                connection_id: uuid.UUID, request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "integration.manage")
        connection = self.repository.connection(tenant_id, connection_id)
        if connection is None:
            raise PlatformError("not_found", "Integração não encontrada", 404)
        if connection.enabled:
            connection.enabled = False
            connection.disabled_at = utcnow()
            connection.connection_status = "disconnected"
            connection.encrypted_credentials = None
            audit(self.session, tenant_id, user_id, "integration.disabled", "integration", str(connection.id),
                  request_id, {"provider": connection.provider, "local_credentials_cleared": True})
            self.session.commit()
        return {"id": connection.id, "enabled": connection.enabled, "disabled_at": connection.disabled_at,
                "credential_configured": bool(connection.encrypted_credentials)}

    def sync_now(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                 connection_id: uuid.UUID, request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "integration.manage")
        connection = self.repository.connection(tenant_id, connection_id)
        if connection is None:
            raise PlatformError("not_found", "Integração não encontrada", 404)
        if not connection.enabled:
            raise PlatformError("integration_disabled", "Integração desabilitada", 409)
        if not get_settings().fake_integrations:
            raise PlatformError("integration_adapter_unavailable", "Nenhum adaptador Jira real está configurado; sincronização indisponível", 503)
        if connection.provider != "jira":
            raise PlatformError("provider_not_pollable", "A Fase 1 usa GitHub somente para sugestões fake associadas a uma atribuição", 409)
        run = SyncRun(tenant_id=tenant_id, connection_id=connection.id, status="queued")
        self.repository.add_sync_run(run)
        self.repository.flush()
        SystemRepository(self.session).enqueue_job(tenant_id, "sync.jira", f"jira-sync:{run.id}",
                {"sync_run_id": str(run.id), "connection_id": str(connection.id), "requested_by": str(user_id)})
        audit(self.session, tenant_id, user_id, "integration.sync.queued", "sync_run", str(run.id),
              request_id, {"provider": "jira", "mode": "fake"})
        self.session.commit()
        return {"sync_id": run.id, "status": "queued", "mode": "fake", "items_seen": 0}

    def health(self, tenant_id: uuid.UUID, actor: object, connection_id: uuid.UUID) -> dict[str, object]:
        ensure_can(self.session, actor, "integration.manage")
        connection = self.repository.connection(tenant_id, connection_id)
        if connection is None:
            raise PlatformError("not_found", "Integração não encontrada", 404)
        recent = self.repository.recent_sync_runs(tenant_id, connection_id)
        return {"id": connection.id, "provider": connection.provider, "state": connection.connection_status,
                "last_sync_at": connection.last_sync_at,
                "recent_runs": [{"id": run.id, "status": run.status, "items_seen": run.items_seen,
                                 "error_code": run.error_code} for run in recent],
                "credential_configured": bool(connection.encrypted_credentials)}

    def search_issues(self, tenant_id: uuid.UUID, actor: object, query: str,
                      project_id: uuid.UUID | None = None) -> list[dict[str, object]]:
        projects = self.repository.projects(tenant_id)
        if project_id:
            project = next((item for item in projects if item.id == project_id), None)
            if project is None:
                raise PlatformError("not_found", "Projeto não encontrado", 404)
            if not can_search_project_issues(self.session, actor, project):
                raise PlatformError("forbidden", "Busca exige papel operacional no escopo do Projeto/Time", 403)
            accessible_projects = [project]
        else:
            accessible_projects = [item for item in projects if can_search_project_issues(self.session, actor, item)]
            if not accessible_projects:
                raise PlatformError("forbidden", "Busca exige papel operacional no escopo do Projeto/Time", 403)
        # Results are constrained to the Jira project keys the caller can access.
        project_keys = sorted({item.jira_project_key for item in accessible_projects if item.jira_project_key})
        items = self.repository.search_issues(tenant_id, query, project_keys)
        return [{"id": item.id, "connection_id": item.connection_id, "instance_id": item.instance_id,
                 "issue_id": item.issue_id, "issue_key": item.issue_key, "summary": item.summary,
                 "status": item.status, "sync_state": item.sync_state,
                 "external_updated_at": item.external_updated_at} for item in items]

    def github_suggestions(self, tenant_id: uuid.UUID, actor: object, connection_id: uuid.UUID,
                           assignment_id: uuid.UUID, query: str) -> list[dict[str, object]]:
        connection = self.repository.connection(tenant_id, connection_id)
        assignment = self.repository.assignment(tenant_id, assignment_id)
        if connection is None or connection.provider != "github":
            raise PlatformError("not_found", "Conexão GitHub não encontrada", 404)
        if assignment is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, assignment, "github.suggest")
        return [{"kind": suggestion.kind, "external_id": suggestion.external_id,
                 "title": suggestion.title, "url": suggestion.url, "metadata": suggestion.metadata}
                for suggestion in self.github_fake().suggest(query)]

    def accept_github_suggestion(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                                 connection_id: uuid.UUID, assignment_id: uuid.UUID,
                                 criterion_id: uuid.UUID, external_id: str, title: str,
                                 url: str, request_id: str | None) -> dict[str, object]:
        connection = self.repository.connection(tenant_id, connection_id)
        assignment = self.repository.assignment(tenant_id, assignment_id)
        if connection is None or connection.provider != "github":
            raise PlatformError("not_found", "Conexão GitHub não encontrada", 404)
        if assignment is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, assignment, "evidence.add")
        criterion = self.repository.criterion(tenant_id, criterion_id)
        if criterion is None or criterion.assignment_id != assignment.id:
            raise PlatformError("criterion_not_found", "Critério não encontrado nesta atribuição", 404)
        if not url.startswith(("https://", "http://")):
            raise PlatformError("invalid_url", "URL da evidência GitHub inválida", 422)
        evidence = Evidence(tenant_id=tenant_id, assignment_id=assignment.id, criterion_id=criterion.id,
                            kind="link", value=url, file_name=title,
                            verification_state="not_applicable", created_by=user_id)
        self.repository.add_evidence(evidence)
        audit(self.session, tenant_id, user_id, "github.evidence.confirmed", "evidence", str(evidence.id),
              request_id, {"external_id": external_id})
        self.session.commit()
        return {"id": evidence.id, "external_id": external_id, "title": title, "confirmed": True}

    def schedule_due_syncs(self, tenant_id: uuid.UUID, now: object) -> int:
        """Queue one idempotent periodic Jira snapshot per due connection."""
        from datetime import timedelta, timezone
        if not get_settings().fake_integrations:
            return 0
        interval = timedelta(minutes=5)
        scheduled = 0
        for connection in self.repository.enabled_jira_connections(tenant_id):
            last_sync = connection.last_sync_at
            if last_sync and last_sync.tzinfo is None:
                last_sync = last_sync.replace(tzinfo=timezone.utc)
            if last_sync and now - last_sync < interval:
                continue
            if self.repository.has_active_sync_run(tenant_id, connection.id):
                continue
            bucket = int(now.timestamp() // interval.total_seconds())
            SystemRepository(self.session).enqueue_job(tenant_id, "sync.jira",
                    f"periodic-jira-sync:{connection.id}:{bucket}",
                    {"connection_id": str(connection.id), "scheduled_at": now.isoformat()})
            scheduled += 1
        return scheduled

    def run_sync_job(self, tenant_id: uuid.UUID, payload: dict[str, object], gateway: object):
        """Apply one Jira snapshot; caller owns the worker transaction."""
        raw_connection_id = payload.get("connection_id")
        connection_id = uuid.UUID(str(raw_connection_id)) if raw_connection_id else None
        connection = self.repository.connection(tenant_id, connection_id) if connection_id else None
        if connection is None or connection.provider != "jira" or not connection.enabled:
            raise RuntimeError("jira_connection_not_found_or_disabled")
        raw_sync_run_id = payload.get("sync_run_id")
        sync_run_id = uuid.UUID(str(raw_sync_run_id)) if raw_sync_run_id else None
        sync_run = self.repository.sync_run(tenant_id, sync_run_id) if sync_run_id else None
        if sync_run is None:
            sync_run = SyncRun(tenant_id=tenant_id, connection_id=connection.id,
                               status="running", started_at=utcnow())
            self.repository.add_sync_run(sync_run)
            self.repository.flush()
        else:
            sync_run.status = "running"
            sync_run.started_at = sync_run.started_at or utcnow()

        for issue in self.repository.all_synced_issues(tenant_id, connection.id):
            issue.sync_state = "stale"
        projects = self.repository.active_projects_with_jira_key(tenant_id)
        if projects:
            issues_by_identity = {}
            for project in projects:
                for issue in gateway.list_issues(project.jira_project_key, connection.last_sync_at):
                    issues_by_identity[(issue.instance_id, issue.issue_id)] = issue
            issues = list(issues_by_identity.values())
        else:
            issues = gateway.list_issues(since=connection.last_sync_at)

        for external_issue in issues:
            existing = self.repository.synced_issue_by_identity(
                tenant_id, connection.id, external_issue.instance_id, external_issue.issue_id,
            )
            if existing is None:
                self.repository.synced_issue_add(SyncedIssue(
                    tenant_id=tenant_id, connection_id=connection.id,
                    instance_id=external_issue.instance_id, issue_id=external_issue.issue_id,
                    issue_key=external_issue.issue_key, summary=external_issue.summary,
                    description=external_issue.description, status=external_issue.status,
                    external_updated_at=external_issue.updated_at, sync_state="fresh",
                ))
            else:
                existing.issue_key = external_issue.issue_key
                existing.summary = external_issue.summary
                existing.description = external_issue.description
                existing.status = external_issue.status
                existing.external_updated_at = external_issue.updated_at
                existing.sync_state = "fresh"
        finished = utcnow()
        sync_run.status = "succeeded"
        sync_run.finished_at = finished
        sync_run.items_seen = len(issues)
        sync_run.checkpoint = finished.isoformat()
        connection.last_sync_at = finished
        connection.connection_status = "healthy_fake"
        audit(self.session, tenant_id, None, "integration.sync.completed", "sync_run", str(sync_run.id),
              metadata={"items_seen": len(issues), "mode": "fake"})
        return connection, sync_run

    def mark_sync_failed(self, connection: object | None, sync_run: object | None,
                         error: Exception, job_state: str) -> None:
        if connection is not None:
            connection.connection_status = "degraded_fake"
            for issue in self.repository.all_synced_issues(connection.tenant_id, connection.id):
                issue.sync_state = "stale"
        if sync_run is not None:
            sync_run.error_code = "sync_failed"
            sync_run.error_message = str(error)[:1000]
            sync_run.status = "retrying" if job_state == "retry" else "failed"
            if job_state == "dead":
                sync_run.finished_at = utcnow()
