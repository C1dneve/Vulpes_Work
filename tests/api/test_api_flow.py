from __future__ import annotations

import uuid
from datetime import timedelta
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from vulpes_work.api.app import create_app
from vulpes_work.core.config import get_settings
from vulpes_work.core.db import Base, build_engine, get_db
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.modules.identity.models import (
    Organization,
    OrganizationMembership,
    User,
)
from vulpes_work.modules.integrations.models import (
    IntegrationConnection,
    SyncedIssue,
)
from vulpes_work.modules.system.models import OutboxJob
from vulpes_work.modules.work.models import (
    Assignment,
    AssignmentParticipant,
    Evidence,
)
from vulpes_work.modules.workspace.models import ProjectTeam
from vulpes_work.modules.integrations.adapters.fakes import FakeJiraGateway
from vulpes_work.worker import run_once
from vulpes_work.services.file_security import ScannerUnavailable
from vulpes_work.modules.governance.retention_service import run_tenant_retention


@pytest.fixture()
def platform(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VULPES_ENV", "test")
    monkeypatch.setenv("VULPES_FAKE_INTEGRATIONS", "true")
    monkeypatch.setenv("VULPES_BOOTSTRAP_TOKEN", "test-bootstrap-token-long-enough-123")
    monkeypatch.setenv("VULPES_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes-long")
    # This legacy suite explicitly covers the compatibility adapter. Runtime
    # settings default to cookie-only authentication; production forbids this flag.
    monkeypatch.setenv("VULPES_ALLOW_LEGACY_BEARER", "true")
    monkeypatch.setenv("VULPES_UPLOAD_ROOT", str(tmp_path / "quarantine"))
    get_settings.cache_clear()
    engine = build_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, factory
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
    get_settings.cache_clear()


def test_full_review_and_jira_confirmation_flow(platform, monkeypatch):
    client, factory = platform

    bootstrap = client.post(
        "/api/v1/auth/bootstrap/owner",
        json={
            "token": "test-bootstrap-token-long-enough-123",
            "organization_name": "Vulpes Test",
            "organization_slug": "vulpes-test",
            "email": "owner@example.test",
            "full_name": "Owner Test",
        },
        headers={"X-Request-ID": "not-a-uuid"},
    )
    assert bootstrap.status_code == 201, bootstrap.text
    owner = bootstrap.json()
    token = owner["access_token"]
    org_id = owner["organization"]["id"]
    headers = {"Authorization": f"Bearer {token}", "X-Organization-ID": org_id}
    assert uuid.UUID(bootstrap.headers["X-Request-ID"])

    # The only Owner cannot be suspended until ownership is explicitly transferred.
    owner_suspend = client.post("/api/v1/memberships", headers=headers, json={
        "user_id": owner["user"]["id"], "status": "suspended",
    })
    assert owner_suspend.status_code == 409 and owner_suspend.json()["error"]["code"] == "owner_transfer_required"

    # Administrative ownership alone does not imply operational access.
    denied = client.get("/api/v1/communities", headers=headers)
    assert denied.status_code == 200 and denied.json() == []

    master = client.post("/api/v1/role-bindings", headers=headers, json={
        "user_id": owner["user"]["id"], "role": "master", "scope_type": "organization", "scope_id": None,
    })
    assert master.status_code == 201, master.text

    community = client.post("/api/v1/communities", headers=headers, json={"name": "Produto", "description": "Comunidade piloto"})
    assert community.status_code == 201, community.text
    community_id = community.json()["id"]
    project = client.post("/api/v1/projects", headers=headers, json={
        "community_id": community_id, "name": "Vulpes", "jira_project_key": "VUL", "required_criteria": True,
    })
    assert project.status_code == 201, project.text
    team = client.post("/api/v1/teams", headers=headers, json={"community_id": community_id, "name": "Delivery"})
    assert team.status_code == 201, team.text
    association = client.post(f"/api/v1/projects/{project.json()['id']}/teams/{team.json()['id']}", headers=headers)
    assert association.status_code == 201, association.text

    # An invited DEV user can accept before having an OrganizationMembership. The acceptance
    # provisions the org/community/team memberships and scoped DEV role atomically.
    dev_login = client.post("/api/v1/auth/dev-login", json={"email": "dev@example.test", "full_name": "DEV Example"})
    assert dev_login.status_code == 201, dev_login.text
    dev = dev_login.json()
    dev_headers = {"Authorization": f"Bearer {dev['access_token']}", "X-Organization-ID": org_id}
    invitation = client.post("/api/v1/auth/invitations", headers=headers, json={
        "email": "dev@example.test", "role": "dev_team", "scope_type": "team", "scope_id": team.json()["id"],
    })
    assert invitation.status_code == 201, invitation.text
    accepted = client.post("/api/v1/auth/invitations/accept", headers=dev_headers,
                           params={"token": invitation.json()["acceptance_token"]})
    assert accepted.status_code == 200, accepted.text

    # Organization discovery works before an organization header is selected, and only
    # returns organizations in which the opaque session belongs to an active membership.
    discovered = client.get("/api/v1/auth/organizations", headers={"Authorization": f"Bearer {dev['access_token']}"})
    assert discovered.status_code == 200, discovered.text
    assert [item["id"] for item in discovered.json()["organizations"]] == [org_id]

    # Composite database keys block a project/team association that crosses Communities.
    second_community = client.post("/api/v1/communities", headers=headers, json={"name": "Outra Comunidade"})
    second_project = client.post("/api/v1/projects", headers=headers, json={
        "community_id": second_community.json()["id"], "name": "Projeto fora do escopo", "jira_project_key": "OUT",
    })
    second_team = client.post("/api/v1/teams", headers=headers, json={
        "community_id": second_community.json()["id"], "name": "Outro Time",
    })
    assert second_project.status_code == 201 and second_team.status_code == 201
    duplicate_jira_key = client.post("/api/v1/projects", headers=headers, json={
        "community_id": second_community.json()["id"], "name": "Projeto com chave repetida", "jira_project_key": "VUL",
    })
    assert duplicate_jira_key.status_code == 409 and duplicate_jira_key.json()["error"]["code"] == "jira_project_key_conflict"
    with factory() as db:
        db.add(ProjectTeam(tenant_id=uuid.UUID(org_id), community_id=uuid.UUID(community_id),
                           project_id=uuid.UUID(project.json()["id"]), team_id=uuid.UUID(second_team.json()["id"])))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

    jira = client.post("/api/v1/integrations", headers=headers, json={
        "provider": "jira", "display_name": "Jira fake", "external_instance_id": "fake-jira-instance",
    })
    assert jira.status_code == 201, jira.text
    sync = client.post(f"/api/v1/integrations/{jira.json()['id']}/sync", headers=headers)
    assert sync.status_code == 202 and sync.json()["status"] == "queued", sync.text
    gateway = FakeJiraGateway()
    with factory() as sync_db:
        assert run_once(sync_db, gateway, schedule=False)  # Process only the explicit fake polling job.

    # A DEV scoped to the first Community cannot discover issues belonging to another one
    # even when the external Jira connection is shared by the Organization.
    with factory() as db:
        db.add(SyncedIssue(tenant_id=uuid.UUID(org_id), connection_id=uuid.UUID(jira.json()["id"]),
                           instance_id="fake-jira-instance", issue_id="20099", issue_key="OUT-99",
                           summary="Segredo de outra Comunidade", status="To Do"))
        db.commit()
    dev_cross_community = client.get("/api/v1/integrations/issues/search?q=Segredo", headers=dev_headers)
    assert dev_cross_community.status_code == 200 and dev_cross_community.json() == []
    dev_global_search = client.get("/api/v1/search?q=Segredo", headers=dev_headers)
    assert dev_global_search.status_code == 200 and dev_global_search.json()["jira_issues"] == []
    master_cross_community = client.get("/api/v1/integrations/issues/search?q=Segredo", headers=headers)
    assert master_cross_community.status_code == 200 and len(master_cross_community.json()) == 1

    # Catalog endpoints follow the same scoped rules: the DEV can see only their
    # Community, associated Project and Team; the central Master can manage all.
    dev_communities = client.get("/api/v1/communities", headers=dev_headers)
    dev_projects = client.get("/api/v1/projects", headers=dev_headers)
    dev_teams = client.get("/api/v1/teams", headers=dev_headers)
    assert len(dev_communities.json()) == 1 and dev_communities.json()[0]["id"] == community_id
    assert len(dev_projects.json()) == 1 and dev_projects.json()[0]["id"] == project.json()["id"]
    assert len(dev_teams.json()) == 1 and dev_teams.json()[0]["id"] == team.json()["id"]
    assert len(client.get("/api/v1/projects", headers=headers).json()) == 2
    assert len(client.get("/api/v1/teams", headers=headers).json()) == 2

    found = client.get("/api/v1/integrations/issues/search?q=VUL-1", headers=headers)
    assert found.status_code == 200 and len(found.json()) == 1, found.text
    issue = found.json()[0]
    assignment = client.post("/api/v1/assignments", headers=headers, json={
        "project_id": project.json()["id"], "team_id": team.json()["id"], "jira_connection_id": jira.json()["id"],
        "instance_id": issue["instance_id"], "issue_id": issue["issue_id"], "issue_key": issue["issue_key"],
        "title": issue["summary"], "responsible_user_id": dev["user"]["id"],
    })
    assert assignment.status_code == 201, assignment.text
    assignment_id = assignment.json()["id"]

    # Protected states cannot be reached through the generic transition endpoint.
    for protected_state in ("in_review", "approved", "changes_requested", "completed"):
        bypass = client.post(f"/api/v1/assignments/{assignment_id}/transition", headers=headers,
                             json={"target_state": protected_state})
        assert bypass.status_code == 409 and bypass.json()["error"]["code"] == "reserved_transition"

    # Tenant-scoped actor references are constrained by the database, not just API filters.
    with factory() as db:
        foreign_org = Organization(slug="foreign-org", name="Foreign Org")
        foreign_user = User(email="foreign@example.test", full_name="Foreign User")
        db.add_all([foreign_org, foreign_user])
        db.flush()
        db.add(OrganizationMembership(tenant_id=foreign_org.id, user_id=foreign_user.id, status="active"))
        db.commit()
        db.add(AssignmentParticipant(tenant_id=uuid.UUID(org_id), assignment_id=uuid.UUID(assignment_id),
                                     team_id=uuid.UUID(team.json()["id"]), user_id=foreign_user.id))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

    details = client.get(f"/api/v1/assignments/{assignment_id}", headers=headers)
    assert details.status_code == 200, details.text
    dev_details = client.get(f"/api/v1/assignments/{assignment_id}", headers=dev_headers)
    assert dev_details.status_code == 200, dev_details.text
    comment = client.post(f"/api/v1/assignments/{assignment_id}/comments", headers=dev_headers,
                          json={"body": "Iniciei a execução como DEV"})
    assert comment.status_code == 201, comment.text
    criteria = details.json()["criteria"]
    assert len(criteria) == 1  # Given/When/Then was imported from the fake Jira description.
    criterion_id = criteria[0]["id"]
    evidence = client.post(f"/api/v1/assignments/{assignment_id}/criteria/{criterion_id}/evidence", headers=headers,
                           json={"kind": "text", "value": "Evidência verificável do teste de integração"})
    assert evidence.status_code == 201, evidence.text

    # Files enter private quarantine first; only an explicit clean scanner verdict enables download.
    file_upload = client.post(
        f"/api/v1/assignments/{assignment_id}/criteria/{criterion_id}/files",
        headers=headers,
        files={"file": ("evidence.txt", b"Evidencia de teste em UTF-8", "text/plain")},
    )
    assert file_upload.status_code == 202, file_upload.text
    file_id = file_upload.json()["id"]
    assert file_upload.json()["verification_state"] == "quarantine"
    blocked_download = client.get(f"/api/v1/evidence/{file_id}/download", headers=headers)
    assert blocked_download.status_code == 409
    import vulpes_work.modules.work.service as work_service_module
    monkeypatch.setattr(work_service_module, "clamav_scan_file", lambda *_args, **_kwargs: "clean")
    # Daily retention jobs may be queued before this scan. Drain the local outbox
    # until the target evidence receives its scanner verdict, without assuming order.
    for _ in range(12):
        with factory() as scan_db:
            scanned = scan_db.get(Evidence, uuid.UUID(file_id))
            if scanned is not None and scanned.verification_state == "verified":
                break
        with factory() as scan_db:
            assert run_once(scan_db, schedule=False)
    with factory() as scan_db:
        scanned = scan_db.get(Evidence, uuid.UUID(file_id))
        assert scanned is not None and scanned.verification_state == "verified"
    clean_download = client.get(f"/api/v1/evidence/{file_id}/download", headers=headers)
    assert clean_download.status_code == 200
    assert clean_download.content == b"Evidencia de teste em UTF-8"
    assert clean_download.headers["x-content-type-options"] == "nosniff"

    # An infected verdict rejects the evidence and removes its quarantined bytes.
    infected_upload = client.post(
        f"/api/v1/assignments/{assignment_id}/criteria/{criterion_id}/files",
        headers=headers, files={"file": ("infected.txt", b"EICAR TEST SIGNATURE", "text/plain")},
    )
    assert infected_upload.status_code == 202, infected_upload.text
    infected_id = infected_upload.json()["id"]
    monkeypatch.setattr(work_service_module, "clamav_scan_file", lambda *_args, **_kwargs: "infected")
    with factory() as scan_db:
        assert run_once(scan_db, schedule=False)
    with factory() as scan_db:
        infected = scan_db.get(Evidence, uuid.UUID(infected_id))
        assert infected is not None and infected.verification_state == "rejected"
        assert infected.scan_error == "malware_detected"
    assert client.get(f"/api/v1/evidence/{infected_id}/download", headers=headers).status_code == 409

    # Scanner outage keeps bytes quarantined and unavailable for download.
    unavailable_upload = client.post(
        f"/api/v1/assignments/{assignment_id}/criteria/{criterion_id}/files",
        headers=headers, files={"file": ("scanner-down.txt", b"pending scan", "text/plain")},
    )
    assert unavailable_upload.status_code == 202, unavailable_upload.text
    unavailable_id = unavailable_upload.json()["id"]
    def scanner_down(*_args, **_kwargs):
        raise ScannerUnavailable("test scanner unavailable")
    monkeypatch.setattr(work_service_module, "clamav_scan_file", scanner_down)
    with factory() as scan_db:
        assert run_once(scan_db, schedule=False)
        pending_scan = scan_db.get(Evidence, uuid.UUID(unavailable_id))
        assert pending_scan is not None and pending_scan.verification_state == "quarantine"
    assert client.get(f"/api/v1/evidence/{unavailable_id}/download", headers=headers).status_code == 409

    rejected_upload = client.post(
        f"/api/v1/assignments/{assignment_id}/criteria/{criterion_id}/files",
        headers=headers,
        files={"file": ("payload.svg", b"<svg/>", "image/svg+xml")},
    )
    assert rejected_upload.status_code == 422

    move = client.post(f"/api/v1/assignments/{assignment_id}/transition", headers=headers,
                       json={"target_state": "in_progress"})
    assert move.status_code == 200 and move.json()["state"] == "in_progress", move.text
    submission = client.post(f"/api/v1/assignments/{assignment_id}/submit-review", headers=headers)
    assert submission.status_code == 202 and submission.json()["state"] == "in_review", submission.text
    dev_decision = client.post(f"/api/v1/reviews/{assignment_id}/decisions", headers=dev_headers,
                               json={"criterion_id": criterion_id, "decision": "approved"})
    assert dev_decision.status_code == 403  # DEV executes and submits evidence, never approves.
    claim = client.post(f"/api/v1/reviews/{assignment_id}/claim", headers=headers)
    assert claim.status_code == 201, claim.text
    decision = client.post(f"/api/v1/reviews/{assignment_id}/decisions", headers=headers,
                           json={"criterion_id": criterion_id, "decision": "approved", "comment": "Aceito"})
    assert decision.status_code == 201 and decision.json()["state"] == "approved", decision.text

    with factory() as db:
        clean_evidence = db.get(Evidence, uuid.UUID(file_id))
        assert clean_evidence is not None and clean_evidence.verification_state == "verified"
        assert (clean_evidence.storage_key or "").startswith("clean/")
        clean_path = __import__("vulpes_work.services.file_security", fromlist=["resolve_storage_path"]).resolve_storage_path(
            get_settings().upload_root, clean_evidence.storage_key,
        )
        assert clean_path.is_file()
        jobs = db.scalars(select(OutboxJob).where(OutboxJob.tenant_id == uuid.UUID(org_id))).all()
        assert len(jobs) == 5  # Jira sync, three file scans, and pending Jira transition.
        assert sorted(job.state for job in jobs) == ["pending", "retry", "succeeded", "succeeded", "succeeded"]
        assert run_once(db, gateway, schedule=False)
        completed = db.get(Assignment, uuid.UUID(assignment_id))
        assert completed is not None and completed.state == "completed", [job.last_error for job in jobs]
        assert completed.is_active_issue_link is False
        assert sorted(job.state for job in jobs) == ["retry", "succeeded", "succeeded", "succeeded", "succeeded"]

    final_details = client.get(f"/api/v1/assignments/{assignment_id}", headers=headers)
    assert final_details.status_code == 200
    assert [event["to_state"] for event in final_details.json()["history"]] == ["assigned", "in_progress", "in_review", "approved", "completed"]
    history_endpoint = client.get(f"/api/v1/assignments/{assignment_id}/history", headers=headers)
    assert history_endpoint.status_code == 200 and len(history_endpoint.json()) == 5

    # Disconnect starts the integration-cache clock and clears any local credential ciphertext.
    disabled = client.post(f"/api/v1/integrations/{jira.json()['id']}/disable", headers=headers)
    assert disabled.status_code == 200 and disabled.json()["enabled"] is False
    # After 24 months, content and evidence expire except for items explicitly under
    # legal hold. The retention service runs every category once per UTC day, so this
    # scenario deliberately exercises all due categories in one daily execution.
    hold = client.post("/api/v1/retention/holds", headers=headers, json={
        "category": "evidence", "resource_type": "evidence", "resource_id": file_id,
        "reason": "Preservar evidência para validação contratual em andamento", "review_days": 90,
    })
    assert hold.status_code == 201, hold.text
    with factory() as db:
        connection = db.get(IntegrationConnection, uuid.UUID(jira.json()["id"]))
        terminal_assignment = db.get(Assignment, uuid.UUID(assignment_id))
        assert connection is not None and connection.disabled_at is not None
        assert terminal_assignment is not None
        retention_now = utcnow()
        connection.disabled_at = retention_now - timedelta(days=31)
        terminal_assignment.completed_at = retention_now - timedelta(days=800)
        db.commit()
        outcomes = run_tenant_retention(
            db, uuid.UUID(org_id), get_settings().upload_root, now=retention_now,
        )
        assert outcomes["integration_cache"]["deleted"] >= 1
        assert outcomes["assignment_content"]["state"] == "succeeded"
        assert outcomes["evidence"]["deleted"] >= 3
        db.commit()
        cached_issues = db.scalars(select(SyncedIssue).where(
            SyncedIssue.tenant_id == uuid.UUID(org_id), SyncedIssue.connection_id == connection.id,
        )).all()
        # The unreferenced foreign-Community item is removed; the assignment-linked
        # Jira identity remains only as a tombstone to preserve referential integrity.
        assert len(cached_issues) == 1
        assert cached_issues[0].sync_state == "expired"
        assert cached_issues[0].description is None and cached_issues[0].raw_metadata == {}
        remaining_evidence = db.scalars(select(Evidence).where(
            Evidence.tenant_id == uuid.UUID(org_id), Evidence.assignment_id == uuid.UUID(assignment_id),
        )).all()
        assert len(remaining_evidence) == 1 and str(remaining_evidence[0].id) == file_id
        assert terminal_assignment.content_redacted_at is not None
        assert terminal_assignment.title == "Atribuição encerrada (conteúdo expirado)"

    # Suspending and later reactivating the organization membership does not silently
    # reinstate the user's former DEV scope or team membership.
    suspended = client.post("/api/v1/memberships", headers=headers, json={"user_id": dev["user"]["id"], "status": "suspended"})
    assert suspended.status_code == 201, suspended.text
    assert client.get(f"/api/v1/assignments/{assignment_id}", headers=dev_headers).status_code == 403
    reactivated = client.post("/api/v1/memberships", headers=headers, json={"user_id": dev["user"]["id"], "status": "active"})
    assert reactivated.status_code == 201, reactivated.text
    assert client.get("/api/v1/communities", headers=dev_headers).json() == []
    revoke_team = client.post(f"/api/v1/teams/{team.json()['id']}/memberships", headers=headers, json={
        "user_id": dev["user"]["id"], "status": "removed",
    })
    assert revoke_team.status_code == 201, revoke_team.text


def test_app_factory_openapi_and_production_docs_policy(platform):
    _client, _factory = platform
    from vulpes_work.api.app import create_app

    production_settings = replace(get_settings(), app_env="production", cors_origins=())
    app = create_app(settings=production_settings)
    assert app.docs_url is None and app.redoc_url is None
    with TestClient(app) as client:
        meta = client.get("/api/v1/meta")
        assert meta.status_code == 200
        assert meta.json() == {"service": "vulpes-work-api", "api_version": "v1"}
        assert client.get("/api/v1/openapi.json").status_code == 200
        assert client.get("/api/v1/docs").status_code == 404
        assert client.get("/api/v1/redoc").status_code == 404


def test_production_requires_https_public_web_url(monkeypatch):
    monkeypatch.setenv("VULPES_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:password@localhost/vulpes")
    monkeypatch.setenv("VULPES_SECRET_KEY", "production-secret-that-is-32-bytes-minimum")
    monkeypatch.setenv("IDENTITY_RATE_LIMIT_SECRET", "production-rate-limit-secret-distinct-32-bytes")
    monkeypatch.setenv("PUBLIC_WEB_URL", "http://app.example.test")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="HTTPS"):
        get_settings()
    monkeypatch.setenv("PUBLIC_WEB_URL", "https://app.example.test")
    get_settings.cache_clear()
    assert get_settings().public_web_url == "https://app.example.test"
    get_settings.cache_clear()


def test_fake_integrations_are_opt_in_in_development(monkeypatch):
    monkeypatch.setenv("VULPES_ENV", "development")
    monkeypatch.setenv("VULPES_SECRET_KEY", "development-secret-that-is-32-bytes-minimum")
    monkeypatch.delenv("VULPES_FAKE_INTEGRATIONS", raising=False)
    get_settings.cache_clear()
    assert get_settings().fake_integrations is False
    monkeypatch.setenv("VULPES_FAKE_INTEGRATIONS", "true")
    get_settings.cache_clear()
    assert get_settings().fake_integrations is True
    get_settings.cache_clear()


def test_production_requires_explicit_secret_and_bootstrap_token(monkeypatch):
    monkeypatch.setenv("VULPES_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:password@localhost/vulpes")
    monkeypatch.delenv("VULPES_SECRET_KEY", raising=False)
    monkeypatch.delenv("VULPES_BOOTSTRAP_TOKEN", raising=False)
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="VULPES_SECRET_KEY explícita"):
        get_settings()
    monkeypatch.setenv("VULPES_SECRET_KEY", "production-secret-that-is-32-bytes-minimum")
    monkeypatch.setenv("IDENTITY_RATE_LIMIT_SECRET", "production-rate-limit-secret-distinct-32-bytes")
    monkeypatch.setenv("PUBLIC_WEB_URL", "https://app.vulpeswork.example")
    monkeypatch.delenv("VULPES_FAKE_INTEGRATIONS", raising=False)
    # Production loads without dev/demo adapters unless they are explicitly requested.
    settings = get_settings()
    assert settings.bootstrap_token is None
    assert settings.fake_integrations is False
    monkeypatch.setenv("VULPES_FAKE_INTEGRATIONS", "true")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="não podem ser habilitadas em produção"):
        get_settings()
    get_settings.cache_clear()




def test_production_bootstrap_is_disabled_without_one_time_token(platform, monkeypatch):
    client, _factory = platform
    import vulpes_work.modules.identity.service as identity_service

    production_settings = replace(get_settings(), app_env="production", bootstrap_token=None)
    monkeypatch.setattr(identity_service, "get_settings", lambda: production_settings)
    response = client.post("/api/v1/auth/bootstrap/owner", json={
        "token": "test-bootstrap-token-long-enough-123", "organization_name": "Blocked",
        "organization_slug": "blocked", "email": "blocked@example.test", "full_name": "Blocked",
    })
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "bootstrap_disabled"


def test_error_envelope_and_health(platform):
    client, _factory = platform
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    body = response.json()
    assert set(body) == {"error", "request_id"}
    assert set(body["error"]) == {"code", "message", "details"}
    assert uuid.UUID(body["request_id"])
    assert client.get("/api/v1/health/live").json() == {"status": "live"}
    bootstrap = client.post("/api/v1/auth/bootstrap/owner", json={
        "token": "test-bootstrap-token-long-enough-123",
        "organization_name": "First", "organization_slug": "first",
        "email": "first@example.test", "full_name": "First Owner",
    })
    assert bootstrap.status_code == 201
    replay = client.post("/api/v1/auth/bootstrap/owner", json={
        "token": "test-bootstrap-token-long-enough-123",
        "organization_name": "Second", "organization_slug": "second",
        "email": "second@example.test", "full_name": "Second Owner",
    })
    assert replay.status_code == 409


def test_integration_credentials_are_encrypted_rotatable_and_revocable(platform, monkeypatch):
    client, factory = platform
    from cryptography.fernet import Fernet

    from vulpes_work.modules.integrations.models import IntegrationConnection
    from vulpes_work.core.security import CredentialCipher

    owner = client.post("/api/v1/auth/bootstrap/owner", json={
        "token": "test-bootstrap-token-long-enough-123",
        "organization_name": "Credential Test", "organization_slug": "credential-test",
        "email": "security@example.test", "full_name": "Security Owner",
    })
    assert owner.status_code == 201, owner.text
    headers = {"Authorization": f"Bearer {owner.json()['access_token']}",
               "X-Organization-ID": owner.json()["organization"]["id"]}
    old_key = Fernet.generate_key().decode("ascii")
    new_key = Fernet.generate_key().decode("ascii")
    secret = "unit-test-secret-not-a-real-credential"
    monkeypatch.setenv("VULPES_CREDENTIAL_KEYS", old_key)

    created = client.post("/api/v1/integrations", headers=headers, json={
        "provider": "jira", "display_name": "Jira fake secured", "credentials": {"api_token": secret},
    })
    assert created.status_code == 201, created.text
    assert created.json()["credential_configured"] is True
    assert secret not in created.text
    with factory() as db:
        stored = db.get(IntegrationConnection, uuid.UUID(created.json()["id"]))
        assert stored is not None and stored.encrypted_credentials
        ciphertext = bytes(stored.encrypted_credentials)
        assert secret.encode() not in ciphertext
        assert CredentialCipher().decrypt(ciphertext).find(secret) >= 0

    monkeypatch.setenv("VULPES_CREDENTIAL_KEYS", f"{new_key},{old_key}")
    rotated = client.post(f"/api/v1/integrations/{created.json()['id']}/credentials/rotate", headers=headers)
    assert rotated.status_code == 200, rotated.text
    with factory() as db:
        stored = db.get(IntegrationConnection, uuid.UUID(created.json()["id"]))
        assert stored is not None and stored.encrypted_credentials
        assert CredentialCipher().decrypt(bytes(stored.encrypted_credentials)).find(secret) >= 0

    monkeypatch.setenv("VULPES_CREDENTIAL_KEYS", new_key)
    with factory() as db:
        stored = db.get(IntegrationConnection, uuid.UUID(created.json()["id"]))
        assert stored is not None and stored.encrypted_credentials
        assert CredentialCipher().decrypt(bytes(stored.encrypted_credentials)).find(secret) >= 0

    revoked = client.delete(f"/api/v1/integrations/{created.json()['id']}/credentials", headers=headers)
    assert revoked.status_code == 200, revoked.text
    listed = client.get("/api/v1/integrations", headers=headers)
    item = next(row for row in listed.json() if row["id"] == created.json()["id"])
    assert item["credential_configured"] is False


def test_failed_jira_sync_marks_cached_issues_stale_and_connection_degraded(platform):
    client, factory = platform
    owner = client.post("/api/v1/auth/bootstrap/owner", json={
        "token": "test-bootstrap-token-long-enough-123",
        "organization_name": "Sync Failure Test", "organization_slug": "sync-failure-test",
        "email": "sync-owner@example.test", "full_name": "Sync Owner",
    })
    assert owner.status_code == 201, owner.text
    headers = {"Authorization": f"Bearer {owner.json()['access_token']}",
               "X-Organization-ID": owner.json()["organization"]["id"]}
    created = client.post("/api/v1/integrations", headers=headers, json={
        "provider": "jira", "display_name": "Jira fake failure case",
    })
    assert created.status_code == 201, created.text
    connection_id = uuid.UUID(created.json()["id"])
    tenant_id = uuid.UUID(owner.json()["organization"]["id"])
    with factory() as db:
        db.add(SyncedIssue(tenant_id=tenant_id, connection_id=connection_id,
                           instance_id="fake-jira-instance", issue_id="cached-1", issue_key="CACHE-1",
                           summary="Cached issue", status="To Do", sync_state="fresh"))
        db.commit()

    queued = client.post(f"/api/v1/integrations/{connection_id}/sync", headers=headers)
    assert queued.status_code == 202, queued.text

    class BrokenJiraGateway(FakeJiraGateway):
        def list_issues(self, *args, **kwargs):
            raise RuntimeError("fake_upstream_unavailable")

    with factory() as db:
        assert run_once(db, BrokenJiraGateway(), schedule=False)
        cached = db.scalar(select(SyncedIssue).where(SyncedIssue.issue_id == "cached-1"))
        assert cached is not None and cached.sync_state == "stale"

    health = client.get(f"/api/v1/integrations/{connection_id}/health", headers=headers)
    assert health.status_code == 200, health.text
    assert health.json()["state"] == "degraded_fake"
    assert health.json()["recent_runs"][0]["status"] == "retrying"
    assert health.json()["recent_runs"][0]["error_code"] == "sync_failed"



def test_bootstrap_status_default_retention_and_owner_legal_hold(platform):
    client, _factory = platform
    assert client.get("/api/v1/auth/bootstrap/status").json() == {"completed": False}
    owner = client.post("/api/v1/auth/bootstrap/owner", json={
        "token": "test-bootstrap-token-long-enough-123",
        "organization_name": "Retention API", "organization_slug": "retention-api",
        "email": "retention-owner@example.test", "full_name": "Retention Owner",
    })
    assert owner.status_code == 201, owner.text
    assert client.get("/api/v1/auth/bootstrap/status").json() == {"completed": True}
    headers = {"Authorization": f"Bearer {owner.json()['access_token']}",
               "X-Organization-ID": owner.json()["organization"]["id"]}

    policies = client.get("/api/v1/retention", headers=headers)
    assert policies.status_code == 200, policies.text
    values = {item["category"]: item for item in policies.json()}
    assert values["assignment_content"]["retention_days"] == 730
    assert values["audit_critical"]["retention_days"] == 1095
    assert values["operational_logs"]["retention_days"] == 90

    invalid = client.put("/api/v1/retention/evidence", headers=headers, params={"retention_days": 5})
    assert invalid.status_code == 422
    approved = client.put("/api/v1/retention/evidence", headers=headers, params={"retention_days": 800})
    assert approved.status_code == 200 and approved.json()["approved"] is True

    hold = client.post("/api/v1/retention/holds", headers=headers, json={
        "category": "evidence", "reason": "Preservar evidências do incidente de homologação.",
        "review_days": 90,
    })
    assert hold.status_code == 201, hold.text
    listed = client.get("/api/v1/retention/holds", headers=headers)
    assert listed.status_code == 200 and len(listed.json()) == 1
    released = client.post(f"/api/v1/retention/holds/{hold.json()['id']}/release", headers=headers)
    assert released.status_code == 200 and released.json()["status"] == "released"


def test_phase1_oidc_rejects_non_google_issuer(monkeypatch):
    from vulpes_work.services.oidc import configured_oidc_client
    monkeypatch.setenv("OIDC_ISSUER", "https://example-idp.test")
    monkeypatch.setenv("OIDC_CLIENT_ID", "client-id")
    monkeypatch.setenv("OIDC_CLIENT_SECRET", "client-secret")
    with pytest.raises(ValueError, match="somente Google OIDC"):
        configured_oidc_client()


def test_fake_integrations_are_never_composed_when_disabled():
    from vulpes_work.modules.integrations.providers import build_github_gateway, build_jira_gateway

    settings = replace(get_settings(), fake_integrations=False)
    assert build_jira_gateway(settings) is None
    assert build_github_gateway(settings) is None


def test_production_worker_does_not_require_rate_limit_hmac_secret(monkeypatch):
    monkeypatch.setenv("VULPES_ENV", "production")
    monkeypatch.setenv("VULPES_PROCESS_ROLE", "worker")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://worker:password@localhost/vulpes")
    monkeypatch.setenv("VULPES_SECRET_KEY", "production-secret-that-is-32-bytes-minimum")
    monkeypatch.setenv("PUBLIC_WEB_URL", "https://app.vulpeswork.example")
    monkeypatch.delenv("IDENTITY_RATE_LIMIT_SECRET", raising=False)
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.identity_rate_limit_secret is None
    get_settings.cache_clear()


def test_production_api_requires_independent_rate_limit_hmac_secret(monkeypatch):
    monkeypatch.setenv("VULPES_ENV", "production")
    monkeypatch.setenv("VULPES_PROCESS_ROLE", "api")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://runtime:password@localhost/vulpes")
    monkeypatch.setenv("VULPES_SECRET_KEY", "production-secret-that-is-32-bytes-minimum")
    monkeypatch.setenv("PUBLIC_WEB_URL", "https://app.vulpeswork.example")
    monkeypatch.delenv("IDENTITY_RATE_LIMIT_SECRET", raising=False)
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="IDENTITY_RATE_LIMIT_SECRET explícita"):
        get_settings()
    get_settings.cache_clear()


def test_production_worker_does_not_require_rate_limit_hmac_secret(monkeypatch):
    monkeypatch.setenv("VULPES_ENV", "production")
    monkeypatch.setenv("VULPES_PROCESS_ROLE", "worker")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://worker:password@localhost/vulpes")
    monkeypatch.setenv("VULPES_SECRET_KEY", "production-secret-that-is-32-bytes-minimum")
    monkeypatch.setenv("PUBLIC_WEB_URL", "https://app.vulpeswork.example")
    monkeypatch.delenv("IDENTITY_RATE_LIMIT_SECRET", raising=False)
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.identity_rate_limit_secret is None
    get_settings.cache_clear()


def test_production_api_requires_independent_rate_limit_hmac_secret(monkeypatch):
    monkeypatch.setenv("VULPES_ENV", "production")
    monkeypatch.setenv("VULPES_PROCESS_ROLE", "api")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://runtime:password@localhost/vulpes")
    monkeypatch.setenv("VULPES_SECRET_KEY", "production-secret-that-is-32-bytes-minimum")
    monkeypatch.setenv("PUBLIC_WEB_URL", "https://app.vulpeswork.example")
    monkeypatch.delenv("IDENTITY_RATE_LIMIT_SECRET", raising=False)
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="IDENTITY_RATE_LIMIT_SECRET explícita"):
        get_settings()
    get_settings.cache_clear()


def test_production_rate_limit_secret_must_not_equal_app_secret(monkeypatch):
    monkeypatch.setenv("VULPES_ENV", "production")
    monkeypatch.setenv("VULPES_PROCESS_ROLE", "api")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://runtime:password@localhost/vulpes")
    shared_secret = "production-secret-that-is-32-bytes-minimum"
    monkeypatch.setenv("VULPES_SECRET_KEY", shared_secret)
    monkeypatch.setenv("IDENTITY_RATE_LIMIT_SECRET", shared_secret)
    monkeypatch.setenv("PUBLIC_WEB_URL", "https://app.vulpeswork.example")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="deve ser diferente"):
        get_settings()
    get_settings.cache_clear()
