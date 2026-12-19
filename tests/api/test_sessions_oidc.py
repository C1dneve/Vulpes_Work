from __future__ import annotations

import sys
import types
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from vulpes_work.api.app import create_app
from vulpes_work.core.config import get_settings
from vulpes_work.core.db import Base, build_engine, get_db
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.core.passwords import hash_password
from vulpes_work.core.security import create_session, renew_session, resolve_session, token_hash
from vulpes_work.modules.identity.models import (
    ExternalIdentity,
    IdentitySecurityEvent,
    User,
    UserSession,
)
from vulpes_work.modules.identity.service import IdentityService


@pytest.fixture()
def platform(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VULPES_ENV", "test")
    monkeypatch.setenv("VULPES_FAKE_INTEGRATIONS", "true")
    monkeypatch.setenv("VULPES_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes-long")
    monkeypatch.setenv("VULPES_UPLOAD_ROOT", str(tmp_path / "quarantine"))
    monkeypatch.setenv("PUBLIC_WEB_URL", "http://localhost:5173")
    monkeypatch.setenv("VULPES_CORS_ORIGINS", "http://localhost:5173")
    monkeypatch.setenv("VULPES_ALLOW_LEGACY_BEARER", "false")
    monkeypatch.delenv("OIDC_CLIENT_ID", raising=False)
    monkeypatch.delenv("OIDC_CLIENT_SECRET", raising=False)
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
    with TestClient(app, follow_redirects=False) as client:
        yield client, factory
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
    get_settings.cache_clear()


def _create_user_session(factory, *, email: str = "session@example.test", password: str | None = None):
    with factory() as db:
        user = User(
            email=email,
            full_name="Session Test",
            password_hash=hash_password(password) if password else None,
            email_verified_at=utcnow(),
        )
        db.add(user)
        db.flush()
        token, csrf, expires = create_session(db, user)
        db.flush()
        user_id = user.id
        session_id = db.scalar(select(UserSession.id).where(UserSession.token_hash == token_hash(token)))
        db.commit()
        return user_id, session_id, token, csrf, expires


class FakeGoogleClient:
    client_id = "test-google-client"

    def __init__(self, claims: dict[str, object]):
        self.claims = claims
        self.authorize_calls = 0

    async def authorize_redirect(self, request, redirect_uri: str):
        request.session["fake_google_state"] = "test-state-123"
        request.session["fake_google_redirect_uri"] = redirect_uri
        from starlette.responses import RedirectResponse

        return RedirectResponse(
            "https://accounts.google.com/o/oauth2/v2/auth?state=test-state-123&code_challenge=test-challenge",
            status_code=302,
        )

    async def authorize_access_token(self, request):
        self.authorize_calls += 1
        if request.query_params.get("state") != request.session.get("fake_google_state"):
            raise RuntimeError("invalid or replayed state")
        return {"userinfo": self.claims}


def _claims(subject: str, email: str = "google@example.test") -> dict[str, object]:
    return {
        "iss": "https://accounts.google.com",
        "aud": "test-google-client",
        "sub": subject,
        "email": email,
        "email_verified": True,
        "name": "Google Example",
    }


def test_cookie_session_rejects_bearer_and_csrf_protects_logout(platform):
    client, factory = platform
    user_id, session_id, raw_session, _initial_csrf, _expires = _create_user_session(factory)
    with factory() as db:
        created_event = db.scalar(select(IdentitySecurityEvent).where(
            IdentitySecurityEvent.user_id == user_id,
            IdentitySecurityEvent.event_type == "session.created",
        ))
        assert created_event is not None

    bearer_only = client.get("/api/v1/auth/session", headers={"Authorization": f"Bearer {raw_session}"})
    assert bearer_only.status_code == 401

    client.cookies.set("vw_session", raw_session)
    session_response = client.get("/api/v1/auth/session")
    assert session_response.status_code == 200, session_response.text
    assert session_response.json()["authenticated"] is True

    before = client.post("/api/v1/auth/logout", headers={"Origin": "http://localhost:5173"})
    assert before.status_code == 403
    with factory() as db:
        session_record = db.get(UserSession, session_id)
        assert session_record is not None and session_record.revoked_at is None

    csrf_response = client.get("/api/v1/auth/csrf")
    assert csrf_response.status_code == 200
    raw_csrf = csrf_response.json()["csrf_token"]
    with factory() as db:
        session_record = db.get(UserSession, session_id)
        assert session_record is not None
        assert session_record.csrf_token_hash == token_hash(raw_csrf)
        assert raw_csrf not in session_record.csrf_token_hash

    wrong_origin = client.post(
        "/api/v1/auth/logout",
        headers={"Origin": "https://attacker.example", "X-CSRF-Token": raw_csrf},
    )
    assert wrong_origin.status_code == 403

    logged_out = client.post(
        "/api/v1/auth/logout",
        headers={"Origin": "http://localhost:5173", "X-CSRF-Token": raw_csrf},
    )
    assert logged_out.status_code == 200, logged_out.text
    with factory() as db:
        session_record = db.get(UserSession, session_id)
        assert session_record is not None and session_record.revoked_at is not None
        assert db.scalar(select(IdentitySecurityEvent).where(
            IdentitySecurityEvent.event_type == "session.logout",
        )) is not None


def test_csrf_rejection_does_not_renew_session(platform):
    client, factory = platform
    _user_id, session_id, raw_session, _csrf, _expires = _create_user_session(factory)
    with factory() as db:
        session_record = db.get(UserSession, session_id)
        assert session_record is not None
        original_activity = utcnow() - timedelta(minutes=10)
        session_record.last_activity_at = original_activity
        db.commit()
    client.cookies.set("vw_session", raw_session)

    rejected = client.post("/api/v1/auth/logout", headers={"Origin": "http://localhost:5173"})
    assert rejected.status_code == 403
    with factory() as db:
        session_record = db.get(UserSession, session_id)
        assert session_record is not None
        stored_activity = session_record.last_activity_at
        if stored_activity.tzinfo is not None:
            stored_activity = stored_activity.replace(tzinfo=None)
        assert stored_activity == original_activity.replace(tzinfo=None)


def test_session_renewal_respects_idle_and_absolute_expiry(platform):
    _client, factory = platform
    _user_id, session_id, raw_session, _csrf, _expires = _create_user_session(factory)
    current = utcnow() + timedelta(minutes=6)
    with factory() as db:
        resolved = resolve_session(db, raw_session, now=current, renew=False)
        assert resolved is not None
        session_record = resolved[1]
        absolute = session_record.absolute_expires_at
        assert renew_session(db, session_record, now=current) is True
        expires_at = session_record.expires_at
        absolute_expires_at = absolute
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=current.tzinfo)
        if absolute_expires_at.tzinfo is None:
            absolute_expires_at = absolute_expires_at.replace(tzinfo=current.tzinfo)
        assert expires_at <= absolute_expires_at
        assert session_record.last_activity_at.replace(tzinfo=current.tzinfo) == current

    with factory() as db:
        session_record = db.get(UserSession, session_id)
        assert session_record is not None
        expired = resolve_session(db, raw_session, now=session_record.absolute_expires_at + timedelta(seconds=1))
        assert expired is None
        assert session_record.revoked_at is not None


def test_disabled_user_invalidates_cookie_session(platform):
    _client, factory = platform
    user_id, session_id, raw_session, _csrf, _expires = _create_user_session(factory)
    with factory() as db:
        user = db.get(User, user_id)
        assert user is not None
        user.is_active = False
        db.commit()
        assert resolve_session(db, raw_session) is None
        session_record = db.get(UserSession, session_id)
        assert session_record is not None and session_record.revoked_at is not None


def test_google_oidc_login_creates_global_account_and_sets_cookie(platform, monkeypatch):
    client, factory = platform
    import vulpes_work.modules.identity.router as identity_router

    fake_google = FakeGoogleClient(_claims("google-subject-1"))
    monkeypatch.setattr(identity_router, "configured_oidc_client", lambda: (fake_google, "https://accounts.google.com"))

    started = client.get("/api/v1/auth/oidc/login")
    assert started.status_code == 302
    assert started.headers["cache-control"] == "no-store"
    assert started.headers["referrer-policy"] == "no-referrer"
    assert "vw_oidc_context=" in started.headers.get("set-cookie", "")
    assert "vw_session=" not in started.headers.get("set-cookie", "")
    assert "access_token" not in started.headers["location"]

    callback = client.get("/api/v1/auth/oidc/callback?state=test-state-123&code=fake-code")
    assert callback.status_code == 303, callback.text
    assert callback.headers["location"].endswith("/login?oidc=success")
    assert any("vw_session=" in value for value in callback.headers.get_list("set-cookie"))
    assert "access_token" not in callback.headers["location"]
    with factory() as db:
        user = db.scalar(select(User).where(User.email_normalized == "google@example.test"))
        assert user is not None and user.email_verified_at is not None
        assert db.scalar(select(ExternalIdentity).where(ExternalIdentity.user_id == user.id)) is not None
        # Google signup does not create a legacy Organization.
        from vulpes_work.modules.identity.models import OrganizationMembership
        assert db.scalar(select(OrganizationMembership).where(OrganizationMembership.user_id == user.id)) is None

    replay = client.get("/api/v1/auth/oidc/callback?state=test-state-123&code=fake-code")
    assert replay.status_code == 303
    assert replay.headers["location"].endswith("/login?oidc=failed")
    assert "code=" not in replay.headers["location"]
    assert replay.headers["cache-control"] == "no-store"


def test_google_login_does_not_auto_link_existing_local_email(platform):
    _client, factory = platform
    user_id, _session_id, _token, _csrf, _expires = _create_user_session(
        factory, email="google@example.test", password="local-password-long-enough",
    )
    with factory() as db:
        service = IdentityService(db)
        with pytest.raises(PlatformError) as exc:
            service.google_login("https://accounts.google.com", _claims("different-google-subject"))
        assert exc.value.status_code == 409
        assert db.scalar(select(ExternalIdentity).where(ExternalIdentity.user_id == user_id)) is None


def test_google_link_requires_recent_password_reauthentication_and_is_explicit(platform, monkeypatch):
    client, factory = platform
    import vulpes_work.modules.identity.router as identity_router

    password = "local-password-long-enough"
    user_id, _session_id, raw_session, _csrf, _expires = _create_user_session(
        factory, email="local-link@example.test", password=password,
    )
    client.cookies.set("vw_session", raw_session)
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    fake_google = FakeGoogleClient(_claims("google-link-subject", "another-email@example.test"))
    monkeypatch.setattr(identity_router, "configured_oidc_client", lambda: (fake_google, "https://accounts.google.com"))

    rejected = client.post(
        "/api/v1/auth/oidc/link/start", json={"password": "incorrect-password"},
        headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf},
    )
    assert rejected.status_code == 401

    started = client.post(
        "/api/v1/auth/oidc/link/start", json={"password": password},
        headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf},
    )
    assert started.status_code == 302, started.text
    callback = client.get("/api/v1/auth/oidc/callback?state=test-state-123&code=fake-code")
    assert callback.status_code == 303, callback.text
    assert callback.headers["location"].endswith("/account/security?google=linked")
    with factory() as db:
        identity = db.scalar(select(ExternalIdentity).where(ExternalIdentity.subject == "google-link-subject"))
        assert identity is not None and identity.user_id == user_id
        event = db.scalar(select(IdentitySecurityEvent).where(
            IdentitySecurityEvent.event_type == "google.identity_linked",
            IdentitySecurityEvent.user_id == user_id,
        ))
        assert event is not None


def test_link_rejects_identity_already_owned_by_another_user(platform):
    _client, factory = platform
    first_user_id, *_ = _create_user_session(factory, email="first@example.test")
    second_user_id, *_ = _create_user_session(factory, email="second@example.test")
    with factory() as db:
        first_user = db.get(User, first_user_id)
        second_user = db.get(User, second_user_id)
        assert first_user is not None and second_user is not None
        db.add(ExternalIdentity(
            user_id=first_user_id, provider="google", issuer="https://accounts.google.com",
            subject="already-used-subject",
        ))
        db.commit()
        with pytest.raises(PlatformError) as exc:
            IdentityService(db).link_google_identity(second_user, "https://accounts.google.com", _claims("already-used-subject"))
        assert exc.value.status_code == 409


def test_oidc_client_configuration_requests_pkce_s256(platform, monkeypatch):
    _client, _factory = platform
    monkeypatch.setenv("OIDC_CLIENT_ID", "test-google-client")
    monkeypatch.setenv("OIDC_CLIENT_SECRET", "test-google-secret")
    monkeypatch.setenv("OIDC_REDIRECT_URI", "http://localhost:8080/api/v1/auth/oidc/callback")
    get_settings.cache_clear()
    captured: dict[str, object] = {}

    class FakeOAuth:
        def register(self, **kwargs):
            captured.update(kwargs)
            setattr(self, kwargs["name"], types.SimpleNamespace(client_id=kwargs["client_id"]))

    authlib = types.ModuleType("authlib")
    integrations = types.ModuleType("authlib.integrations")
    starlette_client = types.ModuleType("authlib.integrations.starlette_client")
    starlette_client.OAuth = FakeOAuth
    monkeypatch.setitem(sys.modules, "authlib", authlib)
    monkeypatch.setitem(sys.modules, "authlib.integrations", integrations)
    monkeypatch.setitem(sys.modules, "authlib.integrations.starlette_client", starlette_client)

    from vulpes_work.services.oidc import configured_oidc_client

    client, issuer = configured_oidc_client()
    assert issuer == "https://accounts.google.com"
    assert client.client_id == "test-google-client"
    assert captured["client_kwargs"] == {
        "scope": "openid email profile", "code_challenge_method": "S256",
    }


def test_logout_all_revokes_sessions_across_devices(platform):
    client, factory = platform
    user_id, first_session_id, first_token, _csrf, _expires = _create_user_session(factory)
    with factory() as db:
        user = db.get(User, user_id)
        assert user is not None
        second_token, _second_csrf, _second_expiry = create_session(db, user)
        db.flush()
        second_session_id = db.scalar(select(UserSession.id).where(
            UserSession.token_hash == token_hash(second_token),
        ))
        db.commit()

    client.cookies.set("vw_session", first_token)
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    response = client.post(
        "/api/v1/auth/logout-all",
        headers={"Origin": "http://localhost:5173", "X-CSRF-Token": csrf},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "logged_out_all"
    with factory() as db:
        first = db.get(UserSession, first_session_id)
        second = db.get(UserSession, second_session_id)
        assert first is not None and first.revoked_at is not None
        assert second is not None and second.revoked_at is not None
        events = db.scalars(select(IdentitySecurityEvent).where(
            IdentitySecurityEvent.user_id == user_id,
            IdentitySecurityEvent.event_type == "session.logout_all",
        )).all()
        assert len(events) == 1


def test_google_claims_require_verified_email_and_matching_audience(platform):
    _client, _factory = platform
    from vulpes_work.modules.identity.router import _validated_claims

    unverified = _claims("unverified-subject")
    unverified["email_verified"] = False
    with pytest.raises(PlatformError):
        _validated_claims(unverified, "https://accounts.google.com", "test-google-client")

    wrong_audience = _claims("wrong-audience")
    wrong_audience["aud"] = "another-client"
    with pytest.raises(PlatformError):
        _validated_claims(wrong_audience, "https://accounts.google.com", "test-google-client")

    wrong_issuer = _claims("wrong-issuer")
    wrong_issuer["iss"] = "https://issuer.example"
    with pytest.raises(PlatformError):
        _validated_claims(wrong_issuer, "https://accounts.google.com", "test-google-client")


def test_oidc_credentials_require_fixed_redirect_uri(platform, monkeypatch):
    _client, _factory = platform
    monkeypatch.setenv("OIDC_CLIENT_ID", "test-google-client")
    monkeypatch.setenv("OIDC_CLIENT_SECRET", "test-google-secret")
    monkeypatch.delenv("OIDC_REDIRECT_URI", raising=False)
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="OIDC_REDIRECT_URI fixa"):
        get_settings()


def test_organization_header_does_not_authenticate_without_cookie(platform):
    client, _factory = platform
    response = client.get(
        "/api/v1/auth/me",
        headers={"X-Organization-ID": str(uuid.uuid4())},
    )
    assert response.status_code == 401


def test_google_link_reauthentication_is_rate_limited(platform):
    client, _factory = platform
    password = "local-password-long-enough"
    _user_id, _session_id, raw_session, _initial_csrf, _expires = _create_user_session(
        _factory, email="rate-link@example.test", password=password,
    )
    client.cookies.set("vw_session", raw_session)
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    headers = {"Origin": "http://localhost:5173", "X-CSRF-Token": csrf}

    responses = [
        client.post("/api/v1/auth/oidc/link/start", json={"password": "wrong-password-value"}, headers=headers)
        for _ in range(6)
    ]
    assert [item.status_code for item in responses[:5]] == [401] * 5
    assert responses[5].status_code == 429
    assert responses[5].headers.get("retry-after")


def test_google_link_reauthentication_is_rate_limited(platform):
    client, factory = platform
    password = "local-password-long-enough"
    _user_id, _session_id, raw_session, _initial_csrf, _expires = _create_user_session(
        factory, email="rate-link@example.test", password=password,
    )
    client.cookies.set("vw_session", raw_session)
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    headers = {"Origin": "http://localhost:5173", "X-CSRF-Token": csrf}

    responses = [
        client.post("/api/v1/auth/oidc/link/start", json={"password": "wrong-password-value"}, headers=headers)
        for _ in range(6)
    ]
    assert [item.status_code for item in responses[:5]] == [401] * 5
    assert responses[5].status_code == 429
    assert responses[5].headers.get("retry-after")


def test_google_oidc_local_email_conflict_redirects_without_code(platform, monkeypatch):
    client, factory = platform
    _create_user_session(factory, email="local-existing@example.test", password="local-password-long-enough")
    import vulpes_work.modules.identity.router as identity_router

    fake_google = FakeGoogleClient(_claims("new-google-subject", "local-existing@example.test"))
    monkeypatch.setattr(identity_router, "configured_oidc_client", lambda: (fake_google, "https://accounts.google.com"))
    assert client.get("/api/v1/auth/oidc/login").status_code == 302
    callback = client.get("/api/v1/auth/oidc/callback?state=test-state-123&code=authorization-secret")
    assert callback.status_code == 303
    assert callback.headers["location"].endswith("/login?oidc=use_local_login")
    assert "authorization-secret" not in callback.headers["location"]
    assert callback.headers["cache-control"] == "no-store"
    assert "vw_session" not in "".join(callback.headers.get_list("set-cookie"))


def test_deployment_access_logs_do_not_record_oauth_query_strings():
    project_root = Path(__file__).resolve().parents[2]
    api_dockerfile = (project_root / "infrastructure/docker/api.Dockerfile").read_text(encoding="utf-8")
    nginx_config = (project_root / "apps/web/nginx.conf").read_text(encoding="utf-8")

    assert "--no-access-log" in api_dockerfile
    assert '"$request_method $uri $server_protocol"' in nginx_config
    assert "$request " not in nginx_config
    assert "$args" not in nginx_config
    assert "$proxy_add_x_forwarded_for" not in nginx_config
    assert "proxy_set_header X-Forwarded-For $remote_addr;" in nginx_config
