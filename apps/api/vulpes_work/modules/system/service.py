"""Operational use cases for liveness/readiness reporting."""

from datetime import datetime, timedelta, timezone

from vulpes_work.modules.system.repository import SystemRepository


class SystemService:
    def __init__(self, repository: SystemRepository) -> None:
        self._repository = repository

    def readiness(self) -> dict[str, str]:
        self._repository.check_database_connection()
        heartbeat = self._repository.latest_worker_heartbeat()
        worker_state = "not_seen"
        if heartbeat is not None:
            seen = heartbeat.last_seen_at
            if seen.tzinfo is None:
                seen = seen.replace(tzinfo=timezone.utc)
            worker_state = "ok" if seen >= datetime.now(timezone.utc) - timedelta(seconds=90) else "stale"
        return {
            "status": "ready" if worker_state == "ok" else "degraded",
            "database": "ok",
            "worker": worker_state,
        }
