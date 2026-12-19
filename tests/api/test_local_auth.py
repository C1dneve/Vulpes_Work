from __future__ import annotations

from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from vulpes_work.core.model_mixins import utcnow
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.config import get_settings
from vulpes_work.core.db import Base, build_engine, get_db
from pathlib import Path
from vulpes_work.core.passwords import hash_password, verify_password
from vulpes_work.core.security import authenticate_token, token_hash
from vulpes_work.modules.identity.models import (
    EmailVerification,
    IdentityRateLimitCounter,
    IdentitySecurityEvent,
    Organization,
    PasswordReset,
    User,
    UserSession,
)
from vulpes_work.modules.identity.rate_limit import PersistentRateLimiter
from vulpes_work.modules.identity.router import get_identity_mailer
from vulpes_work.services.mail import FakeMailer


@pytest.fixture()
def platform(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VULPES_ENV", "test")
    monkeypatch.setenv("VULPES_FAKE_INTEGRATIONS", "true")
    monkeypatch.setenv("VULPES_BOOTSTRAP_TOKEN", "test-bootstrap-token-long-enough-123")
    monkeypatch.setenv("VULPES_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes-long")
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

    from vulpes_work.api.app import create_app
    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, factory
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
    get_settings.cache_clear()


def _token_from_message(message: tuple[str, str, str]) -> str:
    body = message[2]
    for line in body.splitlines():
        if "token=" in line:
            return parse_qs(urlparse(line.strip()).query)["token"][0]
    raise AssertionError("E-mail de teste não contém link com token")


def _client_with_mailer(platform, mailer: FakeMailer):
    client, factory = platform
    client.app.dependency_overrides[get_identity_mailer] = lambda: mailer
    return client, factory


def test_argon2id_phc_hash_verifies_and_rejects_wrong_password():
    encoded = hash_password("correct horse battery staple")
    assert encoded.startswith("$argon2id$")
    assert verify_password("correct horse battery staple", encoded)
    assert not verify_password("wrong password", encoded)
    assert not verify_password("anything", "not-a-phc-hash")


@pytest.mark.parametrize("password", ["short", "x" * 129])
def test_argon2id_enforces_password_length(password: str):
    with pytest.raises(ValueError):
        hash_password(password)


def test_register_verify_login_and_reject_verification_replay(platform):
    mailer = FakeMailer()
    client, factory = _client_with_mailer(platform, mailer)

    response = client.post("/api/v1/auth/register", json={
        "email": "  Alice@Example.test ",
        "full_name": "Alice Example",
        "password": "correct horse battery staple",
    })
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "accepted"
    assert response.json()["email_delivery_configured"] is False
    assert len(mailer.messages) == 1

    with factory() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.test"))
        assert user is not None
        assert user.password_hash and user.password_hash.startswith("$argon2id$")
        assert user.email_verified_at is None
        assert db.scalar(select(Organization.id).limit(1)) is None
        record = db.scalar(select(EmailVerification).where(EmailVerification.user_id == user.id))
        assert record is not None
        registration_event = db.scalar(select(IdentitySecurityEvent).where(
            IdentitySecurityEvent.user_id == user.id,
            IdentitySecurityEvent.event_type == "account.registered",
        ))
        assert registration_event is not None
        raw_token = _token_from_message(mailer.messages[0])
        assert record.token_hash == token_hash(raw_token)
        assert raw_token != record.token_hash

    # Unknown, wrong-password and unverified account states are externally neutral.
    unverified = client.post("/api/v1/auth/login", json={
        "email": "alice@example.test", "password": "correct horse battery staple",
    })
    unknown = client.post("/api/v1/auth/login", json={
        "email": "nobody@example.test", "password": "correct horse battery staple",
    })
    assert unverified.status_code == unknown.status_code == 401
    assert unverified.json()["error"]["message"] == unknown.json()["error"]["message"]

    verified = client.post("/api/v1/auth/email/verify", json={"token": raw_token})
    assert verified.status_code == 200
    with factory() as db:
        verified_user = db.scalar(select(User).where(User.email == "alice@example.test"))
        assert verified_user is not None
        assert db.scalar(select(IdentitySecurityEvent).where(
            IdentitySecurityEvent.user_id == verified_user.id,
            IdentitySecurityEvent.event_type == "email.verified",
        )) is not None
    assert verified.json() == {"status": "verified"}
    replay = client.post("/api/v1/auth/email/verify", json={"token": raw_token})
    assert replay.status_code == 400

    login = client.post("/api/v1/auth/login", json={
        "email": "ALICE@example.test", "password": "correct horse battery staple",
    })
    assert login.status_code == 200, login.text
    data = login.json()
    assert "access_token" not in data and "_session_cookie_token" not in data
    assert data["user"]["email_verified"] is True
    assert "vw_session" in client.cookies
    set_cookie = login.headers["set-cookie"]
    assert "HttpOnly" in set_cookie
    assert "SameSite=lax" in set_cookie
    assert "Path=/" in set_cookie
    assert "Domain=" not in set_cookie
    assert login.headers["cache-control"] == "no-store"
    assert login.headers["referrer-policy"] == "no-referrer"
    with factory() as db:
        assert authenticate_token(db, client.cookies.get("vw_session")) is not None


def test_login_cookie_is_secure_when_production(platform, monkeypatch):
    from dataclasses import replace
    from vulpes_work.modules.identity import router as identity_router

    client, factory = platform
    with factory() as db:
        user = User(
            email="secure-cookie@example.test",
            full_name="Secure Cookie",
            password_hash=hash_password("correct horse battery staple"),
            email_verified_at=utcnow(),
        )
        db.add(user)
        db.commit()

    production_settings = replace(get_settings(), app_env="production")
    monkeypatch.setattr(identity_router, "get_settings", lambda: production_settings)
    response = client.post("/api/v1/auth/login", json={
        "email": "secure-cookie@example.test",
        "password": "correct horse battery staple",
    })

    assert response.status_code == 200, response.text
    assert "Secure" in response.headers["set-cookie"]
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "access_token" not in response.json()


def test_registration_is_neutral_for_existing_email(platform):
    mailer = FakeMailer()
    client, factory = _client_with_mailer(platform, mailer)
    payload = {
        "email": "same@example.test",
        "full_name": "Same User",
        "password": "correct horse battery staple",
    }
    first = client.post("/api/v1/auth/register", json=payload)
    second = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == second.status_code == 202
    assert first.json() == second.json()
    assert len(mailer.messages) == 1
    with factory() as db:
        assert len(db.scalars(select(User).where(User.email_normalized == "same@example.test")).all()) == 1


def test_resend_verification_revokes_previous_token(platform):
    mailer = FakeMailer()
    client, factory = _client_with_mailer(platform, mailer)
    payload = {
        "email": "resend@example.test",
        "full_name": "Resend User",
        "password": "correct horse battery staple",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 202
    original_token = _token_from_message(mailer.messages[0])

    # Make the first interval bucket appear expired without waiting 60 seconds.
    with factory() as db:
        limiter = PersistentRateLimiter(db)
        db.query(IdentityRateLimitCounter).filter(
            IdentityRateLimitCounter.scope == "verification_resend_interval"
        ).delete()
        db.commit()

    resent = client.post("/api/v1/auth/email/resend", json={"email": payload["email"]})
    assert resent.status_code == 202
    assert resent.json()["message"] == client.post(
        "/api/v1/auth/email/resend", json={"email": "unknown@example.test"}
    ).json()["message"]
    assert len(mailer.messages) == 2
    replacement_token = _token_from_message(mailer.messages[1])
    assert replacement_token != original_token
    assert client.post("/api/v1/auth/email/verify", json={"token": original_token}).status_code == 400
    assert client.post("/api/v1/auth/email/verify", json={"token": replacement_token}).status_code == 200


def test_forgot_password_is_neutral_and_reset_revokes_sessions(platform):
    mailer = FakeMailer()
    client, factory = _client_with_mailer(platform, mailer)
    register = client.post("/api/v1/auth/register", json={
        "email": "reset@example.test",
        "full_name": "Reset User",
        "password": "correct horse battery staple",
    })
    assert register.status_code == 202
    verification_token = _token_from_message(mailer.messages[-1])
    assert client.post("/api/v1/auth/email/verify", json={"token": verification_token}).status_code == 200

    login = client.post("/api/v1/auth/login", json={
        "email": "reset@example.test", "password": "correct horse battery staple",
    })
    assert login.status_code == 200
    old_session_token = client.cookies.get("vw_session")
    assert old_session_token
    assert "access_token" not in login.json()

    known = client.post("/api/v1/auth/password/forgot", json={"email": "reset@example.test"})
    unknown = client.post("/api/v1/auth/password/forgot", json={"email": "missing@example.test"})
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    reset_token = _token_from_message(mailer.messages[-1])
    assert "reset-password" in mailer.messages[-1][2]

    reset = client.post("/api/v1/auth/password/reset", json={
        "token": reset_token,
        "new_password": "a different and safer password",
    })
    assert reset.status_code == 200
    assert reset.json() == {"status": "password_reset"}
    replay = client.post("/api/v1/auth/password/reset", json={
        "token": reset_token,
        "new_password": "another valid replacement password",
    })
    assert replay.status_code == 400

    with factory() as db:
        assert authenticate_token(db, old_session_token) is None
        user = db.scalar(select(User).where(User.email == "reset@example.test"))
        assert user is not None and verify_password("a different and safer password", user.password_hash)
        assert db.scalar(select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))) is None
        reset_event = db.scalar(select(IdentitySecurityEvent).where(
            IdentitySecurityEvent.user_id == user.id,
            IdentitySecurityEvent.event_type == "password.reset",
        ))
        assert reset_event is not None and reset_event.metadata_json["revoked_sessions"] >= 1

    old_password = client.post("/api/v1/auth/login", json={
        "email": "reset@example.test", "password": "correct horse battery staple",
    })
    new_password = client.post("/api/v1/auth/login", json={
        "email": "reset@example.test", "password": "a different and safer password",
    })
    assert old_password.status_code == 401
    assert new_password.status_code == 200


def test_rate_limiter_fails_closed_when_database_clock_is_unavailable(platform, monkeypatch):
    _client, factory = platform
    with factory() as db:
        limiter = PersistentRateLimiter(db)

        def unavailable_clock():
            raise SQLAlchemyError("simulated database outage")

        monkeypatch.setattr(limiter, "_now", unavailable_clock)
        with pytest.raises(PlatformError) as error:
            limiter.consume("test_scope", "subject", 3, 60)

        assert error.value.status_code == 503
        assert error.value.code == "rate_limit_unavailable"


def test_rate_limiter_fails_closed_when_clearing_counter_fails(platform, monkeypatch):
    _client, factory = platform
    with factory() as db:
        limiter = PersistentRateLimiter(db)

        def unavailable_execute(*_args, **_kwargs):
            raise SQLAlchemyError("simulated database outage")

        monkeypatch.setattr(limiter.session, "execute", unavailable_execute)
        with pytest.raises(PlatformError) as error:
            limiter.clear("login_account_ip_failures", "account-and-ip")

        assert error.value.status_code == 503
        assert error.value.code == "rate_limit_unavailable"


def test_persistent_rate_limiter_uses_hmac_keys_and_enforces_window(platform):
    _client, factory = platform
    with factory() as db:
        limiter = PersistentRateLimiter(db)
        first = limiter.consume("test_scope", "alice@example.test|127.0.0.1", 2, 60)
        second = limiter.consume("test_scope", "alice@example.test|127.0.0.1", 2, 60)
        third = limiter.consume("test_scope", "alice@example.test|127.0.0.1", 2, 60)
        assert first.allowed and second.allowed
        assert not third.allowed
        assert third.retry_after > 0
        assert limiter.digest("test_scope", "alice@example.test|127.0.0.1") != "alice@example.test|127.0.0.1"
        row = db.scalar(select(IdentityRateLimitCounter).where(IdentityRateLimitCounter.scope == "test_scope"))
        assert row is not None
        assert "alice@example.test" not in row.key_digest


def test_rate_limits_register_and_login_with_retry_after(platform):
    client, _factory = platform
    payload = {
        "full_name": "Rate Limit User",
        "password": "correct horse battery staple",
    }
    responses = [
        client.post("/api/v1/auth/register", json={**payload, "email": f"rate-{i}@example.test"})
        for i in range(5)
    ]
    assert all(response.status_code == 202 for response in responses)
    blocked = client.post("/api/v1/auth/register", json={**payload, "email": "rate-extra@example.test"})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_expired_verification_token_is_rejected(platform):
    mailer = FakeMailer()
    client, factory = _client_with_mailer(platform, mailer)
    assert client.post("/api/v1/auth/register", json={
        "email": "expired@example.test", "full_name": "Expired User",
        "password": "correct horse battery staple",
    }).status_code == 202
    raw_token = _token_from_message(mailer.messages[0])
    with factory() as db:
        row = db.scalar(select(EmailVerification).where(EmailVerification.token_hash == token_hash(raw_token)))
        assert row is not None
        row.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    response = client.post("/api/v1/auth/email/verify", json={"token": raw_token})
    assert response.status_code == 400


def test_login_account_ip_limit_is_temporary_and_does_not_permanently_lock_account(platform):
    mailer = FakeMailer()
    client, factory = _client_with_mailer(platform, mailer)
    payload = {
        "email": "login-throttle@example.test",
        "full_name": "Login Throttle",
        "password": "correct horse battery staple",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 202
    verification_token = _token_from_message(mailer.messages[0])
    assert client.post("/api/v1/auth/email/verify", json={"token": verification_token}).status_code == 200

    for _ in range(5):
        response = client.post("/api/v1/auth/login", json={
            "email": payload["email"], "password": "incorrect password value",
        })
        assert response.status_code == 401

    blocked = client.post("/api/v1/auth/login", json={
        "email": payload["email"], "password": payload["password"],
    })
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0

    # Advance only the test counters beyond their 15-minute windows. This proves
    # the limit is temporary and does not permanently disable the account.
    with factory() as db:
        expired_at = utcnow() - timedelta(minutes=16)
        rows = db.scalars(select(IdentityRateLimitCounter).where(
            IdentityRateLimitCounter.scope.in_(("login_ip_attempts", "login_account_ip_failures"))
        )).all()
        assert rows
        for row in rows:
            row.window_started_at = expired_at
            row.expires_at = expired_at
        db.commit()

    recovered = client.post("/api/v1/auth/login", json={
        "email": payload["email"], "password": payload["password"],
    })
    assert recovered.status_code == 200


def test_verification_resend_interval_and_hourly_limit(platform):
    mailer = FakeMailer()
    client, factory = _client_with_mailer(platform, mailer)
    email = "resend-limits@example.test"
    assert client.post("/api/v1/auth/register", json={
        "email": email, "full_name": "Resend Limits",
        "password": "correct horse battery staple",
    }).status_code == 202

    first = client.post("/api/v1/auth/email/resend", json={"email": email})
    assert first.status_code == 202
    immediate_retry = client.post("/api/v1/auth/email/resend", json={"email": email})
    assert immediate_retry.status_code == 429
    assert int(immediate_retry.headers["Retry-After"]) > 0

    # Reset only the 60-second bucket so the hourly cap can be tested quickly.
    for _ in range(2):
        with factory() as db:
            db.query(IdentityRateLimitCounter).filter(
                IdentityRateLimitCounter.scope == "verification_resend_interval"
            ).delete()
            db.commit()
        assert client.post("/api/v1/auth/email/resend", json={"email": email}).status_code == 202

    with factory() as db:
        db.query(IdentityRateLimitCounter).filter(
            IdentityRateLimitCounter.scope == "verification_resend_interval"
        ).delete()
        db.commit()
    limited = client.post("/api/v1/auth/email/resend", json={"email": email})
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) > 0


def test_forgot_password_limit_is_three_per_hour_and_neutral(platform):
    client, _factory = platform
    email = "forgot-limit@example.test"
    responses = [
        client.post("/api/v1/auth/password/forgot", json={"email": email})
        for _ in range(3)
    ]
    assert all(response.status_code == 202 for response in responses)
    assert all(response.json() == responses[0].json() for response in responses)
    blocked = client.post("/api/v1/auth/password/forgot", json={"email": email})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_login_ip_limit_is_twenty_attempts_per_fifteen_minutes(platform, monkeypatch):
    from vulpes_work.modules.identity import local_auth

    # Exercise the API's exact per-IP policy without spending Argon2 work 20
    # times; the dedicated KDF tests above cover the real password verifier.
    monkeypatch.setattr(local_auth, "_dummy_password_hash", lambda: "test-dummy-hash")
    monkeypatch.setattr(local_auth, "verify_password", lambda _password, _encoded: False)
    client, _factory = platform
    for index in range(20):
        response = client.post("/api/v1/auth/login", json={
            "email": f"unknown-{index}@example.test",
            "password": "some valid-length password",
        })
        assert response.status_code == 401
    blocked = client.post("/api/v1/auth/login", json={
        "email": "twenty-first@example.test",
        "password": "some valid-length password",
    })
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_login_ip_limit_counts_malformed_login_requests(platform):
    client, _factory = platform
    for _ in range(20):
        response = client.post("/api/v1/auth/login", json={
            "email": "not-an-email", "password": "some valid-length password",
        })
        assert response.status_code == 422

    blocked = client.post("/api/v1/auth/login", json={
        "email": "valid-syntax@example.test", "password": "some valid-length password",
    })
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_expired_password_reset_token_is_rejected(platform):
    mailer = FakeMailer()
    client, factory = _client_with_mailer(platform, mailer)
    payload = {
        "email": "expired-reset@example.test",
        "full_name": "Expired Reset",
        "password": "correct horse battery staple",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 202
    verify_token = _token_from_message(mailer.messages[-1])
    assert client.post("/api/v1/auth/email/verify", json={"token": verify_token}).status_code == 200
    assert client.post("/api/v1/auth/password/forgot", json={"email": payload["email"]}).status_code == 202
    reset_token = _token_from_message(mailer.messages[-1])
    with factory() as db:
        record = db.scalar(select(PasswordReset).where(PasswordReset.token_hash == token_hash(reset_token)))
        assert record is not None
        record.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    response = client.post("/api/v1/auth/password/reset", json={
        "token": reset_token, "new_password": "new password after expiration",
    })
    assert response.status_code == 400


def test_mailer_failure_does_not_log_address_or_token(platform, monkeypatch):
    from vulpes_work.modules.identity import local_auth
    from vulpes_work.modules.identity.local_auth import LocalAuthService

    class BrokenMailer:
        def send(self, recipient: str, subject: str, body: str) -> None:
            raise RuntimeError(f"provider failed for {recipient}; body={body}")

    messages: list[tuple[object, ...]] = []
    monkeypatch.setattr(local_auth.logger, "warning", lambda *args, **kwargs: messages.append(args))
    _client, factory = platform
    email = "private-address@example.test"
    password = "secret-password-value"
    token = "raw-verification-token-that-must-never-be-logged"
    with factory() as db:
        LocalAuthService(db, BrokenMailer())._deliver(
            email, "Subject", f"password={password}; token={token}",
        )

    assert messages == [("identity email delivery failed; check SMTP configuration",)]
    logged_text = " ".join(str(part) for message in messages for part in message)
    assert email not in logged_text
    assert password not in logged_text
    assert token not in logged_text


def test_register_rate_limit_counter_is_committed_even_for_blocked_requests(platform):
    client, factory = platform
    payload = {"full_name": "Persistent Counter", "password": "correct horse battery staple"}
    for index in range(5):
        assert client.post("/api/v1/auth/register", json={
            **payload, "email": f"persistent-{index}@example.test",
        }).status_code == 202
    for index in range(2):
        blocked = client.post("/api/v1/auth/register", json={
            **payload, "email": f"persistent-blocked-{index}@example.test",
        })
        assert blocked.status_code == 429
    with factory() as db:
        counter = db.scalar(select(IdentityRateLimitCounter).where(
            IdentityRateLimitCounter.scope == "register_ip"
        ))
        assert counter is not None and counter.count == 7


def test_bootstrap_creates_unverified_owner_with_local_password_and_never_logs_in(platform, monkeypatch):
    from vulpes_work.modules.identity.models import EmailVerification, OrganizationMembership
    from vulpes_work.modules.identity.router import get_identity_mailer

    client, factory = platform
    monkeypatch.setenv("VULPES_BOOTSTRAP_TOKEN", "test-bootstrap-token-long-enough-123")
    monkeypatch.setenv("VULPES_ALLOW_LEGACY_BEARER", "false")
    get_settings.cache_clear()
    mailer = FakeMailer()
    client.app.dependency_overrides[get_identity_mailer] = lambda: mailer

    response = client.post("/api/v1/auth/bootstrap/owner", json={
        "token": "test-bootstrap-token-long-enough-123",
        "organization_name": "Primeira Organização",
        "organization_slug": "primeira-organizacao",
        "email": "bootstrap-owner@example.test",
        "full_name": "Bootstrap Owner",
        "password": "a secure bootstrap password",
    })
    assert response.status_code == 201, response.text
    assert response.json()["email_verification_required"] is True
    assert "access_token" not in response.json()
    assert "vw_session" not in client.cookies
    assert len(mailer.messages) == 1
    assert mailer.html_messages[0] and "Verificar e-mail" in mailer.html_messages[0]

    with factory() as db:
        user = db.scalar(select(User).where(User.email == "bootstrap-owner@example.test"))
        assert user is not None and user.password_hash and user.password_hash.startswith("$argon2id$")
        assert user.email_verified_at is None
        assert db.scalar(select(OrganizationMembership).where(OrganizationMembership.user_id == user.id)) is not None
        verification = db.scalar(select(EmailVerification).where(EmailVerification.user_id == user.id))
        assert verification is not None
        raw_token = _token_from_message(mailer.messages[0])
        assert verification.token_hash == token_hash(raw_token)

    rejected_login = client.post("/api/v1/auth/login", json={
        "email": "bootstrap-owner@example.test", "password": "a secure bootstrap password",
    })
    assert rejected_login.status_code == 401
    verified = client.post("/api/v1/auth/email/verify", json={"token": raw_token})
    assert verified.status_code == 200
    logged_in = client.post("/api/v1/auth/login", json={
        "email": "bootstrap-owner@example.test", "password": "a secure bootstrap password",
    })
    assert logged_in.status_code == 200
    assert "vw_session" in client.cookies
    get_settings.cache_clear()


def test_bootstrap_rejects_missing_password_in_cookie_only_mode(platform, monkeypatch):
    from vulpes_work.modules.identity.router import get_identity_mailer

    client, _factory = platform
    monkeypatch.setenv("VULPES_BOOTSTRAP_TOKEN", "test-bootstrap-token-long-enough-123")
    monkeypatch.setenv("VULPES_ALLOW_LEGACY_BEARER", "false")
    get_settings.cache_clear()
    client.app.dependency_overrides[get_identity_mailer] = lambda: FakeMailer()
    response = client.post("/api/v1/auth/bootstrap/owner", json={
        "token": "test-bootstrap-token-long-enough-123",
        "organization_name": "Sem Senha", "organization_slug": "sem-senha",
        "email": "no-password@example.test", "full_name": "No Password",
    })
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "bootstrap_password_required"
    get_settings.cache_clear()
