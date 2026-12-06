from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from vulpes_work.modules.system.service import SystemService


class FakeSystemRepository:
    def __init__(self, heartbeat):
        self.heartbeat = heartbeat
        self.database_checked = False

    def check_database_connection(self):
        self.database_checked = True

    def latest_worker_heartbeat(self):
        return self.heartbeat


def test_readiness_is_ready_when_worker_heartbeat_is_recent():
    repository = FakeSystemRepository(
        SimpleNamespace(last_seen_at=datetime.now(timezone.utc) - timedelta(seconds=5))
    )

    result = SystemService(repository).readiness()

    assert repository.database_checked is True
    assert result == {"status": "ready", "database": "ok", "worker": "ok"}


def test_readiness_is_degraded_when_no_worker_heartbeat_exists():
    repository = FakeSystemRepository(None)

    result = SystemService(repository).readiness()

    assert repository.database_checked is True
    assert result == {"status": "degraded", "database": "ok", "worker": "not_seen"}


def test_readiness_is_degraded_when_worker_heartbeat_is_stale():
    repository = FakeSystemRepository(
        SimpleNamespace(last_seen_at=datetime.now(timezone.utc) - timedelta(minutes=5))
    )

    result = SystemService(repository).readiness()

    assert repository.database_checked is True
    assert result == {"status": "degraded", "database": "ok", "worker": "stale"}
