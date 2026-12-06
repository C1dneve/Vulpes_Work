"""Worker application service: scheduling, dispatch and job transaction boundaries."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
import os
import socket
import uuid

from sqlalchemy.orm import Session

from vulpes_work.core.config import get_settings
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.modules.integrations.adapters.fakes import FakeJiraGateway
from vulpes_work.modules.integrations.models import SyncRun
from vulpes_work.modules.integrations.repository import IntegrationRepository
from vulpes_work.modules.integrations.service import IntegrationService
from vulpes_work.modules.system.models import WorkerHeartbeat
from vulpes_work.modules.system.repository import SystemRepository
from vulpes_work.modules.work.repository import WorkRepository
from vulpes_work.modules.work.service import WorkService
from vulpes_work.modules.integrations.ports import JiraGateway
from vulpes_work.modules.governance.retention_service import ensure_default_retention_policies, run_tenant_retention

logger = logging.getLogger("vulpes_work.worker")
SYNC_INTERVAL = timedelta(minutes=5)


class WorkerService:
    """Coordinates outbox jobs while delegating domain work to feature services."""

    def __init__(self, session: Session, jira_gateway: JiraGateway | None = None) -> None:
        self.session = session
        self.system_repository = SystemRepository(session)
        self.integration_repository = IntegrationRepository(session)
        self.work_repository = WorkRepository(session)
        self.integration_service = IntegrationService(session)
        self.work_service = WorkService(session)
        self.injected_jira_gateway = jira_gateway

    def _set_tenant(self, tenant_id: uuid.UUID) -> None:
        self.system_repository.set_tenant_context(tenant_id)

    def schedule_due_syncs(self, now: datetime | None = None) -> int:
        instant = now or utcnow()
        if not get_settings().fake_integrations:
            return 0
        scheduled = 0
        for tenant_id in self.system_repository.active_organization_ids():
            self._set_tenant(tenant_id)
            scheduled += self.integration_service.schedule_due_syncs(tenant_id, instant)
        self.session.commit()
        return scheduled

    def schedule_due_retention(self, now: datetime | None = None) -> int:
        instant = now or utcnow()
        scheduled = 0
        day_key = instant.date().isoformat()
        for tenant_id in self.system_repository.active_organization_ids():
            self._set_tenant(tenant_id)
            owner_binding = self.system_repository.owner_role_binding(tenant_id)
            if owner_binding is not None:
                ensure_default_retention_policies(self.session, tenant_id, owner_binding.user_id)
            self.system_repository.enqueue_job(
                tenant_id, "retention.run", f"retention-daily:{tenant_id}:{day_key}",
                {"scheduled_date": day_key},
            )
            scheduled += 1
        self.session.commit()
        return scheduled

    def _gateway(self) -> JiraGateway | None:
        if self.injected_jira_gateway is not None:
            return self.injected_jira_gateway
        if get_settings().fake_integrations:
            return FakeJiraGateway()
        return None

    def run_once(self, schedule: bool = True) -> bool:
        worker_id = os.getenv("WORKER_ID", f"{socket.gethostname()}:{os.getpid()}")
        now = utcnow()
        heartbeat = self.system_repository.worker_heartbeat(worker_id)
        if heartbeat is None:
            heartbeat = WorkerHeartbeat(worker_id=worker_id, last_seen_at=now, status="running")
            self.system_repository.add_worker_heartbeat(heartbeat)
        else:
            heartbeat.last_seen_at = now
            heartbeat.status = "running"
        if schedule:
            self.schedule_due_syncs(now)
            self.schedule_due_retention(now)

        job = self.system_repository.claim_next_job()
        if job is None:
            self.session.commit()
            return False

        tenant_id = job.tenant_id
        self._set_tenant(tenant_id)
        heartbeat.current_job_id = str(job.id)
        gateway = self._gateway()
        sync_run = None
        connection = None
        try:
            if job.topic in {"jira.transition", "sync.jira"} and gateway is None:
                raise RuntimeError("jira_adapter_not_configured")

            if job.topic == "jira.transition":
                raw_assignment_id = job.payload.get("assignment_id")
                assignment_id = uuid.UUID(str(raw_assignment_id)) if raw_assignment_id else None
                assignment = self.work_repository.assignment(tenant_id, assignment_id) if assignment_id else None
                if assignment is None:
                    raise RuntimeError("assignment_not_found")
                connection = self.integration_repository.connection(tenant_id, assignment.jira_connection_id)
                if connection is None or connection.provider != "jira":
                    raise RuntimeError("jira_connection_not_found")
                target_status = str(job.payload.get("target_status", "Done"))
                accepted = gateway.transition_issue(
                    assignment.jira_instance_id, assignment.jira_issue_id,
                    target_status, job.idempotency_key,
                )
                confirmed_status = gateway.get_issue_status(
                    assignment.jira_instance_id, assignment.jira_issue_id,
                )
                if not accepted or confirmed_status != target_status:
                    raise RuntimeError("jira_transition_not_confirmed")
                self.work_service.confirm_jira_transition(
                    tenant_id, assignment.id, job.id, confirmed_status,
                )
                job.state = "succeeded"
                job.last_error = None

            elif job.topic == "evidence.scan":
                raw_evidence_id = job.payload.get("evidence_id")
                evidence_id = uuid.UUID(str(raw_evidence_id)) if raw_evidence_id else None
                if evidence_id is None:
                    raise RuntimeError("evidence_not_found")
                # A duplicate scan is idempotently acknowledged without releasing content twice.
                self.work_service.scan_quarantined_evidence(tenant_id, evidence_id)
                job.state = "succeeded"
                job.last_error = None

            elif job.topic == "retention.run":
                settings = get_settings()
                run_tenant_retention(self.session, tenant_id, settings.upload_root)
                job.state = "succeeded"
                job.last_error = None

            elif job.topic == "sync.jira":
                assert gateway is not None
                raw_connection_id = job.payload.get("connection_id")
                connection_id = uuid.UUID(str(raw_connection_id)) if raw_connection_id else None
                connection = self.integration_repository.connection(tenant_id, connection_id) if connection_id else None
                raw_sync_run_id = job.payload.get("sync_run_id")
                sync_run_id = uuid.UUID(str(raw_sync_run_id)) if raw_sync_run_id else None
                sync_run = self.integration_repository.sync_run(tenant_id, sync_run_id) if sync_run_id else None
                if sync_run is None and connection is not None:
                    sync_run = SyncRun(tenant_id=tenant_id, connection_id=connection.id,
                                       status="running", started_at=utcnow())
                    self.integration_repository.add_sync_run(sync_run)
                    self.integration_repository.flush()
                sync_payload = dict(job.payload)
                if sync_run is not None:
                    sync_payload["sync_run_id"] = str(sync_run.id)
                connection, sync_run = self.integration_service.run_sync_job(
                    tenant_id, sync_payload, gateway,
                )
                job.state = "succeeded"
                job.last_error = None

            else:
                raise RuntimeError(f"unsupported_job_topic:{job.topic}")

        except Exception as exc:
            self.system_repository.mark_job_retry(job, str(exc))
            if job.topic == "evidence.scan" and job.state == "dead":
                raw_evidence_id = job.payload.get("evidence_id")
                evidence_id = uuid.UUID(str(raw_evidence_id)) if raw_evidence_id else None
                if evidence_id is not None:
                    self.work_service.reject_exhausted_evidence_scan(tenant_id, evidence_id)
            if job.topic == "sync.jira" and sync_run is not None:
                # mark_sync_failed needs the final retry/dead state after mark_retry.
                self.integration_service.mark_sync_failed(connection, sync_run, exc, job.state)
            logger.warning("job failed", extra={"job_id": str(job.id), "tenant_id": str(tenant_id)})

        finally:
            heartbeat.last_seen_at = utcnow()
            heartbeat.current_job_id = None
            self.session.commit()
        return True

    def stop(self, worker_id: str) -> None:
        self.system_repository.stop_worker(worker_id, utcnow())
        self.session.commit()
