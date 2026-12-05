"""Persistence queries owned by the system/operations module."""

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from vulpes_work.modules.system.models import WorkerHeartbeat


class SystemRepository:
    """Encapsulates database probes and worker-heartbeat lookup."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def check_database_connection(self) -> None:
        self._session.execute(text("SELECT 1"))

    def latest_worker_heartbeat(self) -> WorkerHeartbeat | None:
        statement = select(WorkerHeartbeat).order_by(WorkerHeartbeat.last_seen_at.desc()).limit(1)
        return self._session.scalar(statement)

    def active_organization_ids(self) -> list:
        from vulpes_work.modules.identity.models import Organization
        return list(self._session.scalars(select(Organization.id).where(
            Organization.is_active.is_(True),
        )).all())

    def owner_role_binding(self, tenant_id):
        from vulpes_work.modules.identity.models import RoleBinding
        return self._session.scalar(select(RoleBinding).where(
            RoleBinding.tenant_id == tenant_id, RoleBinding.role == "owner",
            RoleBinding.scope_type == "organization", RoleBinding.scope_id.is_(None),
        ).order_by(RoleBinding.created_at).limit(1))

    def worker_heartbeat(self, worker_id: str) -> WorkerHeartbeat | None:
        return self._session.get(WorkerHeartbeat, worker_id)

    def add_worker_heartbeat(self, heartbeat: WorkerHeartbeat) -> None:
        self._session.add(heartbeat)

    def set_tenant_context(self, tenant_id) -> None:
        from sqlalchemy import text
        self._session.info["tenant_id"] = str(tenant_id)
        self._session.info["tenant_id_uuid"] = tenant_id
        if self._session.get_bind().dialect.name == "postgresql":
            self._session.execute(text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                                  {"tenant_id": str(tenant_id)})

    def stop_worker(self, worker_id: str, stopped_at) -> None:
        heartbeat = self.worker_heartbeat(worker_id)
        if heartbeat is not None:
            heartbeat.status = "stopped"
            heartbeat.current_job_id = None
            heartbeat.last_seen_at = stopped_at

    def enqueue_job(self, tenant_id, topic: str, idempotency_key: str, payload: dict):
        from vulpes_work.modules.system.models import OutboxJob
        existing = self._session.scalar(select(OutboxJob).where(
            OutboxJob.tenant_id == tenant_id,
            OutboxJob.idempotency_key == idempotency_key,
        ))
        if existing is not None:
            return existing
        job = OutboxJob(tenant_id=tenant_id, topic=topic,
                        idempotency_key=idempotency_key, payload=payload)
        self._session.add(job)
        self._session.flush()
        return job

    def recover_expired_jobs(self, now=None, lease_timeout=None,
                             max_attempts: int = 8, batch_size: int = 100) -> int:
        from datetime import datetime, timedelta, timezone
        from vulpes_work.modules.system.models import OutboxJob
        instant = now or datetime.now(timezone.utc)
        timeout = lease_timeout or timedelta(minutes=5)
        cutoff = instant - timeout
        stale = self._session.scalars(
            select(OutboxJob)
            .where(OutboxJob.state == "processing", OutboxJob.locked_at.is_not(None),
                   OutboxJob.locked_at <= cutoff)
            .order_by(OutboxJob.locked_at)
            .limit(batch_size)
            .with_for_update(skip_locked=True)
        ).all()
        for job in stale:
            job.locked_at = None
            job.last_error = "worker_lease_expired"
            if job.topic == "evidence.scan":
                created_at = (job.created_at if job.created_at.tzinfo
                              else job.created_at.replace(tzinfo=timezone.utc))
                if job.attempts >= 5000 or created_at + timedelta(hours=72) <= instant:
                    job.state = "dead"
                else:
                    job.state = "retry"
                    job.available_at = instant + timedelta(seconds=60)
            elif job.attempts >= max_attempts:
                job.state = "dead"
            else:
                job.state = "retry"
                job.available_at = instant
        if stale:
            self._session.flush()
        return len(stale)

    def claim_next_job(self):
        from datetime import datetime, timezone
        from vulpes_work.modules.system.models import OutboxJob
        now = datetime.now(timezone.utc)
        self.recover_expired_jobs(now=now)
        statement = (
            select(OutboxJob)
            .where(OutboxJob.state.in_(["pending", "retry"]), OutboxJob.available_at <= now)
            .order_by(OutboxJob.available_at, OutboxJob.created_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        job = self._session.scalar(statement)
        if job is not None:
            job.state = "processing"
            job.locked_at = now
            job.attempts += 1
        return job

    def mark_job_retry(self, job, error: str, max_attempts: int = 8) -> None:
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc)
        job.last_error = error[:1000]
        job.locked_at = None
        if job.topic == "evidence.scan":
            created_at = (job.created_at if job.created_at.tzinfo
                          else job.created_at.replace(tzinfo=timezone.utc))
            if job.attempts >= 5000 or created_at + timedelta(hours=72) <= now:
                job.state = "dead"
                return
            job.state = "retry"
            job.available_at = now + timedelta(seconds=60)
            return
        if job.attempts >= max_attempts:
            job.state = "dead"
            return
        job.state = "retry"
        job.available_at = now + timedelta(seconds=min(3600, 2 ** min(job.attempts, 10)))
