"""Process runner for the worker application service."""
from __future__ import annotations

import logging
import os
import signal
import socket
import threading
import time

from sqlalchemy.orm import Session, sessionmaker

from vulpes_work.core.config import get_settings
from vulpes_work.core.db import build_engine
from vulpes_work.modules.integrations.ports import JiraGateway
from vulpes_work.modules.integrations.providers import build_jira_gateway
from vulpes_work.modules.system.worker_service import WorkerService

logger = logging.getLogger("vulpes_work.worker")
_STOP_REQUESTED = threading.Event()


def _request_shutdown(_signum: int, _frame: object) -> None:
    # Finish the current synchronous unit of work; do not accept another job.
    _STOP_REQUESTED.set()


def run_once(db: Session, jira_gateway: JiraGateway | None = None, schedule: bool = True) -> bool:
    """Compatibility entrypoint; job behavior lives in WorkerService."""
    gateway = jira_gateway if jira_gateway is not None else build_jira_gateway(get_settings())
    return WorkerService(db, gateway).run_once(schedule=schedule)


def run_worker_loop() -> None:
    settings = get_settings()
    database_url = os.getenv("WORKER_DATABASE_URL") or settings.database_url
    engine = build_engine(database_url)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    jira_gateway = build_jira_gateway(settings)
    _STOP_REQUESTED.clear()
    signal.signal(signal.SIGTERM, _request_shutdown)
    signal.signal(signal.SIGINT, _request_shutdown)
    worker_id = os.getenv("WORKER_ID", f"{socket.gethostname()}:{os.getpid()}")
    logger.info("worker started", extra={"job_id": "", "tenant_id": ""})
    try:
        while not _STOP_REQUESTED.is_set():
            with factory() as db:
                try:
                    WorkerService(db, jira_gateway).run_once()
                except Exception:
                    db.rollback()
                    logger.exception("worker iteration failed")
            _STOP_REQUESTED.wait(settings.worker_poll_seconds)
    finally:
        with factory() as db:
            WorkerService(db).stop(worker_id)
        engine.dispose()
        logger.info("worker stopped", extra={"job_id": "", "tenant_id": ""})


if __name__ == "__main__":
    from vulpes_work.core.logging import configure_logging
    configure_logging()
    run_worker_loop()
