from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
import uuid

import pytest

from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.modules.integrations.adapters.fakes import FakeGitHubGateway, FakeJiraGateway
from vulpes_work.modules.integrations.providers import build_github_gateway, build_jira_gateway
from vulpes_work.modules.integrations.service import IntegrationService
from vulpes_work.modules.system.worker_service import WorkerService


def test_composition_selects_fake_gateways_only_when_enabled():
    settings = replace(get_settings(), fake_integrations=True)
    assert isinstance(build_jira_gateway(settings), FakeJiraGateway)
    assert isinstance(build_github_gateway(settings), FakeGitHubGateway)

    settings_without_fakes = replace(settings, fake_integrations=False)
    assert build_jira_gateway(settings_without_fakes) is None
    assert build_github_gateway(settings_without_fakes) is None


def test_integration_service_does_not_queue_sync_without_injected_jira_gateway(monkeypatch):
    from vulpes_work.modules.integrations import service as integration_service_module

    monkeypatch.setattr(integration_service_module, "ensure_can", lambda *_args: None)
    monkeypatch.setattr(
        integration_service_module,
        "get_settings",
        lambda: SimpleNamespace(fake_integrations=True),
    )

    service = IntegrationService(object(), jira_gateway=None)
    service.repository = SimpleNamespace(
        connection=lambda _tenant_id, _connection_id: SimpleNamespace(enabled=True, provider="jira"),
    )

    with pytest.raises(PlatformError) as error:
        service.sync_now(uuid.uuid4(), uuid.uuid4(), object(), uuid.uuid4(), None)

    assert error.value.code == "integration_adapter_unavailable"
    assert error.value.status_code == 503


def test_integration_service_does_not_offer_github_suggestions_without_gateway(monkeypatch):
    from vulpes_work.modules.integrations import service as integration_service_module

    authorization_calls = []
    monkeypatch.setattr(
        integration_service_module,
        "ensure_assignment_access",
        lambda *_args: authorization_calls.append(True),
    )
    service = IntegrationService(object(), github_gateway=None)
    service.repository = SimpleNamespace(
        connection=lambda _tenant_id, _connection_id: SimpleNamespace(provider="github"),
        assignment=lambda _tenant_id, _assignment_id: SimpleNamespace(id=uuid.uuid4()),
    )

    with pytest.raises(PlatformError) as error:
        service.github_suggestions(uuid.uuid4(), object(), uuid.uuid4(), uuid.uuid4(), "VUL-1")

    assert authorization_calls == [True]
    assert error.value.code == "integration_adapter_unavailable"
    assert error.value.status_code == 503


def test_worker_retries_jira_job_when_no_gateway_is_configured():
    tenant_id = uuid.uuid4()
    job = SimpleNamespace(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        topic="sync.jira",
        state="processing",
        last_error=None,
    )
    heartbeat = SimpleNamespace(
        last_seen_at=None,
        status="running",
        current_job_id=None,
    )

    class FakeSystemRepository:
        def worker_heartbeat(self, _worker_id):
            return heartbeat

        def claim_next_job(self):
            return job

        def mark_job_retry(self, current_job, error):
            current_job.state = "retry"
            current_job.last_error = error

    session = SimpleNamespace(commit=lambda: None)
    worker = WorkerService(session, jira_gateway=None)
    worker.system_repository = FakeSystemRepository()
    worker._set_tenant = lambda _tenant_id: None

    assert worker.jira_gateway is None
    assert worker.integration_service.jira_gateway is None
    assert worker.run_once(schedule=False) is True
    assert job.state == "retry"
    assert job.last_error == "jira_adapter_not_configured"
