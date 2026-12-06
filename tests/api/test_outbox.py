from __future__ import annotations

from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from vulpes_work.core.db import Base, build_engine
from vulpes_work.modules.identity.models import Organization
from vulpes_work.modules.system.models import OutboxJob
from vulpes_work.modules.system.repository import SystemRepository


def _session():
    engine = build_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine, autoflush=False, expire_on_commit=False)
    org = Organization(slug="outbox-test", name="Outbox Test")
    db.add(org)
    db.commit()
    return engine, db, org.id


def test_outbox_enqueue_is_idempotent_and_recovers_abandoned_worker_lease():
    engine, db, tenant_id = _session()
    try:
        repository = SystemRepository(db)
        first = repository.enqueue_job(tenant_id, "test.job", "stable-idempotency-key", {"value": 1})
        duplicate = repository.enqueue_job(tenant_id, "test.job", "stable-idempotency-key", {"value": 2})
        db.commit()
        assert first.id == duplicate.id
        assert duplicate.payload == {"value": 1}
        assert len(db.scalars(select(OutboxJob)).all()) == 1

        claimed = repository.claim_next_job()
        assert claimed is not None and claimed.state == "processing" and claimed.attempts == 1
        claimed.locked_at = datetime.now(timezone.utc) - timedelta(minutes=10)
        db.commit()

        assert repository.recover_expired_jobs() == 1
        db.commit()
        recovered = db.get(OutboxJob, first.id)
        assert recovered is not None and recovered.state == "retry"
        assert recovered.locked_at is None
        assert recovered.last_error == "worker_lease_expired"

        claimed_again = repository.claim_next_job()
        assert claimed_again is not None and claimed_again.id == first.id
        assert claimed_again.state == "processing" and claimed_again.attempts == 2
    finally:
        db.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_expired_job_at_attempt_limit_moves_to_dead_letter():
    engine, db, tenant_id = _session()
    try:
        repository = SystemRepository(db)
        job = repository.enqueue_job(tenant_id, "test.job", "exhausted-key", {})
        db.flush()
        job.state = "processing"
        job.attempts = 8
        job.locked_at = datetime.now(timezone.utc) - timedelta(minutes=10)
        db.commit()

        assert repository.recover_expired_jobs() == 1
        db.commit()
        stored = db.get(OutboxJob, job.id)
        assert stored is not None and stored.state == "dead"
        assert stored.locked_at is None
    finally:
        db.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_evidence_scan_is_retried_while_quarantined_and_dead_after_72_hours():
    engine, db, tenant_id = _session()
    try:
        repository = SystemRepository(db)
        job = repository.enqueue_job(tenant_id, "evidence.scan", "scan-72h-window", {"evidence_id": "00000000-0000-0000-0000-000000000001"})
        db.flush()
        job.state = "processing"
        job.attempts = 3
        job.locked_at = datetime.now(timezone.utc)
        db.commit()

        repository.mark_job_retry(job, "clamav_unavailable")
        db.commit()
        assert job.state == "retry"
        assert job.available_at > datetime.now(timezone.utc)

        job.state = "processing"
        job.attempts = 4
        job.created_at = datetime.now(timezone.utc) - timedelta(hours=73)
        job.locked_at = datetime.now(timezone.utc)
        db.commit()
        repository.mark_job_retry(job, "clamav_unavailable_after_expiry")
        db.commit()
        assert job.state == "dead"
    finally:
        db.close()
        Base.metadata.drop_all(engine)
        engine.dispose()
