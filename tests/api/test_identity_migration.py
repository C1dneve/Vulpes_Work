from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from vulpes_work.core.db import Base
from vulpes_work.core import model_registry  # noqa: F401 - register every ORM model
from vulpes_work.modules.identity.models import User

API_ROOT = Path(__file__).resolve().parents[2] / "apps" / "api"


def _alembic_config() -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "migrations"))
    return config


def _install_to_0002(database_url: str, monkeypatch) -> None:
    monkeypatch.setenv("MIGRATION_DATABASE_URL", database_url)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    command.upgrade(_alembic_config(), "0002_evidence_retention")


def _seed_user(
    engine,
    *,
    email: str,
    oidc_issuer: str | None = None,
    oidc_subject: str | None = None,
) -> tuple[str, datetime]:
    user_id = uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    # The frozen SQLite baseline stores UUIDs as CHAR(32), matching SQLAlchemy's
    # Uuid(as_uuid=True) SQLite representation.
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO vw_users "
                "(id,email,full_name,oidc_issuer,oidc_subject,is_active,created_at,updated_at) "
                "VALUES (:id,:email,'Legacy User',:issuer,:subject,1,:now,:now)"
            ),
            {
                "id": user_id.hex,
                "email": email,
                "issuer": oidc_issuer,
                "subject": oidc_subject,
                "now": now,
            },
        )
    return user_id.hex, now


def test_m1_1_upgrade_backfills_existing_user_oidc_and_sessions(tmp_path, monkeypatch) -> None:
    database_url = f"sqlite+pysqlite:///{(tmp_path / 'identity-m1-1.sqlite3').as_posix()}"
    _install_to_0002(database_url, monkeypatch)
    engine = create_engine(database_url)
    try:
        oidc_user_id, now = _seed_user(
            engine,
            email="  Existing.Google@Example.COM ",
            oidc_issuer="https://accounts.google.com",
            oidc_subject="google-subject-001",
        )
        local_user_id, _ = _seed_user(engine, email=" Local.User@Example.com ")
        session_id = uuid4().hex
        expires_at = now + timedelta(hours=12)
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO vw_user_sessions "
                    "(id,user_id,token_hash,expires_at,revoked_at,created_at,updated_at) "
                    "VALUES (:id,:user_id,:token_hash,:expires_at,NULL,:created_at,:created_at)"
                ),
                {
                    "id": session_id,
                    "user_id": oidc_user_id,
                    "token_hash": "a" * 64,
                    "expires_at": expires_at,
                    "created_at": now,
                },
            )

        # This module validates the M1.1 schema specifically. M1.2 adds 0004,
        # so target the exact historical revision rather than the moving head.
        command.upgrade(_alembic_config(), "0003_global_identity_models")
        inspector = inspect(engine)
        with engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0003_global_identity_models"
        assert {
            "vw_external_identities",
            "vw_email_verifications",
            "vw_password_resets",
        }.issubset(set(inspector.get_table_names()))

        with engine.connect() as connection:
            account = connection.execute(
                text(
                    "SELECT id,email,email_normalized,password_hash,email_verified_at,full_name,is_active "
                    "FROM vw_users WHERE id=:id"
                ),
                {"id": oidc_user_id},
            ).one()
            assert account.email == "existing.google@example.com"
            assert account.email_normalized == "existing.google@example.com"
            assert account.password_hash is None
            assert account.email_verified_at is not None  # legacy Google flow required email_verified=true
            assert account.full_name == "Legacy User" and bool(account.is_active)

            local_account = connection.execute(
                text("SELECT email_normalized,email_verified_at FROM vw_users WHERE id=:id"),
                {"id": local_user_id},
            ).one()
            assert local_account.email_normalized == "local.user@example.com"
            assert local_account.email_verified_at is None

            identity = connection.execute(
                text(
                    "SELECT user_id,provider,issuer,subject FROM vw_external_identities "
                    "WHERE user_id=:id"
                ),
                {"id": oidc_user_id},
            ).one()
            assert identity.user_id == oidc_user_id
            assert (identity.provider, identity.issuer, identity.subject) == (
                "google",
                "https://accounts.google.com",
                "google-subject-001",
            )

            session = connection.execute(
                text(
                    "SELECT expires_at,absolute_expires_at,last_activity_at,created_at "
                    "FROM vw_user_sessions WHERE id=:id"
                ),
                {"id": session_id},
            ).one()
            assert session.expires_at == session.absolute_expires_at
            assert session.last_activity_at == session.created_at

        # New ORM writes normalize the compatibility email field; the generated
        # column remains the canonical database value.
        with Session(engine) as db:
            user = User(email=" New.User@Example.COM ", full_name="New User")
            db.add(user)
            db.flush()
            assert user.email == "new.user@example.com"
            assert user.email_normalized == "new.user@example.com"
            assert user.display_name == "New User"
            assert user.status == "active"

        # The schema prevents two simultaneous unconsumed tokens of one purpose
        # for the same user and stores only a 64-character digest.
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO vw_email_verifications "
                    "(id,user_id,token_hash,expires_at,created_at,updated_at) "
                    "VALUES (:id,:user_id,:hash,:expires,:now,:now)"
                ),
                {
                    "id": uuid4().hex,
                    "user_id": local_user_id,
                    "hash": "b" * 64,
                    "expires": now + timedelta(hours=24),
                    "now": now,
                },
            )
        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO vw_email_verifications "
                        "(id,user_id,token_hash,expires_at,created_at,updated_at) "
                        "VALUES (:id,:user_id,:hash,:expires,:now,:now)"
                    ),
                    {
                        "id": uuid4().hex,
                        "user_id": local_user_id,
                        "hash": "c" * 64,
                        "expires": now + timedelta(hours=24),
                        "now": now,
                    },
                )

        # A consumed token releases the active-token slot, but an invalid digest length
        # is still rejected by the database constraint.
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE vw_email_verifications SET consumed_at = :now WHERE user_id = :user_id"),
                {"now": now, "user_id": local_user_id},
            )
            connection.execute(
                text(
                    "INSERT INTO vw_email_verifications "
                    "(id,user_id,token_hash,expires_at,created_at,updated_at) "
                    "VALUES (:id,:user_id,:hash,:expires,:now,:now)"
                ),
                {
                    "id": uuid4().hex,
                    "user_id": local_user_id,
                    "hash": "f" * 64,
                    "expires": now + timedelta(hours=24),
                    "now": now,
                },
            )
        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO vw_email_verifications "
                        "(id,user_id,token_hash,expires_at,created_at,updated_at) "
                        "VALUES (:id,:user_id,:hash,:expires,:now,:now)"
                    ),
                    {
                        "id": uuid4().hex,
                        "user_id": oidc_user_id,
                        "hash": "g" * 63,
                        "expires": now + timedelta(hours=24),
                        "now": now,
                    },
                )

        # The canonical generated key prevents case/space variants from becoming
        # separate accounts, even when legacy email text differs byte-for-byte.
        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO vw_users "
                        "(id,email,full_name,is_active,created_at,updated_at) "
                        "VALUES (:id,:email,'Duplicate',1,:now,:now)"
                    ),
                    {
                        "id": uuid4().hex,
                        "email": "EXISTING.GOOGLE@example.com",
                        "now": now,
                    },
                )
    finally:
        engine.dispose()


def test_m1_1_refuses_normalized_email_collisions_without_schema_changes(tmp_path, monkeypatch) -> None:
    database_url = f"sqlite+pysqlite:///{(tmp_path / 'identity-collision.sqlite3').as_posix()}"
    _install_to_0002(database_url, monkeypatch)
    engine = create_engine(database_url)
    try:
        _seed_user(engine, email="Same.Email@example.com")
        _seed_user(engine, email=" same.email@EXAMPLE.com ")
        with pytest.raises(RuntimeError, match="colisões de e-mail"):
            command.upgrade(_alembic_config(), "head")
        assert "email_normalized" not in {column["name"] for column in inspect(engine).get_columns("vw_users")}
        with engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0002_evidence_retention"
    finally:
        engine.dispose()


def test_m1_1_refuses_incomplete_legacy_oidc_pair(tmp_path, monkeypatch) -> None:
    database_url = f"sqlite+pysqlite:///{(tmp_path / 'identity-oidc-partial.sqlite3').as_posix()}"
    _install_to_0002(database_url, monkeypatch)
    engine = create_engine(database_url)
    try:
        _seed_user(engine, email="partial@example.com", oidc_issuer="https://accounts.google.com")
        with pytest.raises(RuntimeError, match="OIDC incompleto"):
            command.upgrade(_alembic_config(), "head")
        assert "email_normalized" not in {column["name"] for column in inspect(engine).get_columns("vw_users")}
    finally:
        engine.dispose()


def test_m1_1_refuses_unsupported_legacy_oidc_issuer(tmp_path, monkeypatch) -> None:
    database_url = f"sqlite+pysqlite:///{(tmp_path / 'identity-oidc-issuer.sqlite3').as_posix()}"
    _install_to_0002(database_url, monkeypatch)
    engine = create_engine(database_url)
    try:
        _seed_user(
            engine,
            email="unsupported@example.com",
            oidc_issuer="https://issuer.example.com",
            oidc_subject="sub-unsupported",
        )
        with pytest.raises(RuntimeError, match="issuers Google suportados"):
            command.upgrade(_alembic_config(), "head")
        assert "email_normalized" not in {column["name"] for column in inspect(engine).get_columns("vw_users")}
    finally:
        engine.dispose()


def test_m1_1_safe_downgrade_preserves_legacy_oidc_columns(tmp_path, monkeypatch) -> None:
    database_url = f"sqlite+pysqlite:///{(tmp_path / 'identity-downgrade.sqlite3').as_posix()}"
    _install_to_0002(database_url, monkeypatch)
    engine = create_engine(database_url)
    try:
        user_id, _ = _seed_user(
            engine,
            email="legacy@example.com",
            oidc_issuer="https://accounts.google.com",
            oidc_subject="legacy-google-subject",
        )
        command.upgrade(_alembic_config(), "head")
        command.downgrade(_alembic_config(), "0002_evidence_retention")
        inspector = inspect(engine)
        assert "vw_external_identities" not in inspector.get_table_names()
        assert "email_normalized" not in {column["name"] for column in inspector.get_columns("vw_users")}
        with engine.connect() as connection:
            legacy = connection.execute(
                text("SELECT email,oidc_issuer,oidc_subject FROM vw_users WHERE id=:id"),
                {"id": user_id},
            ).one()
            assert legacy.email == "legacy@example.com"
            assert legacy.oidc_issuer == "https://accounts.google.com"
            assert legacy.oidc_subject == "legacy-google-subject"
    finally:
        engine.dispose()


def test_identity_metadata_matches_m1_1_schema() -> None:
    assert "vw_external_identities" in Base.metadata.tables
    assert "vw_email_verifications" in Base.metadata.tables
    assert "vw_password_resets" in Base.metadata.tables
    users = Base.metadata.tables["vw_users"]
    assert users.c.email_normalized.computed is not None
    assert users.c.password_hash.nullable is True
    assert users.c.email_verified_at.nullable is True
    sessions = Base.metadata.tables["vw_user_sessions"]
    assert sessions.c.absolute_expires_at.nullable is False
    assert sessions.c.last_activity_at.nullable is False


@pytest.mark.parametrize("token_table", ["vw_email_verifications", "vw_password_resets"])
def test_m1_1_downgrade_refuses_to_delete_issued_tokens(tmp_path, monkeypatch, token_table: str) -> None:
    database_url = f"sqlite+pysqlite:///{(tmp_path / f'identity-downgrade-{token_table}.sqlite3').as_posix()}"
    _install_to_0002(database_url, monkeypatch)
    engine = create_engine(database_url)
    try:
        user_id, now = _seed_user(engine, email="token-owner@example.com")
        command.upgrade(_alembic_config(), "head")
        with engine.begin() as connection:
            connection.execute(
                text(
                    f"INSERT INTO {token_table} "
                    "(id,user_id,token_hash,expires_at,created_at,updated_at) "
                    "VALUES (:id,:user_id,:token_hash,:expires_at,:now,:now)"
                ),
                {
                    "id": uuid4().hex,
                    "user_id": user_id,
                    "token_hash": "e" * 64,
                    "expires_at": now + timedelta(hours=1),
                    "now": now,
                },
            )
        with pytest.raises(RuntimeError, match="há tokens de identidade"):
            command.downgrade(_alembic_config(), "0002_evidence_retention")
        assert "vw_email_verifications" in inspect(engine).get_table_names()
        assert "vw_password_resets" in inspect(engine).get_table_names()
    finally:
        engine.dispose()


def test_m1_1_downgrade_refuses_to_delete_local_password_credentials(tmp_path, monkeypatch) -> None:
    database_url = f"sqlite+pysqlite:///{(tmp_path / 'identity-downgrade-password.sqlite3').as_posix()}"
    _install_to_0002(database_url, monkeypatch)
    engine = create_engine(database_url)
    try:
        user_id, _ = _seed_user(engine, email="password-owner@example.com")
        command.upgrade(_alembic_config(), "head")
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE vw_users SET password_hash = :password_hash WHERE id = :user_id"),
                {"password_hash": "$argon2id$v=19$m=65536,t=3,p=4$example", "user_id": user_id},
            )
        with pytest.raises(RuntimeError, match="há credenciais locais"):
            command.downgrade(_alembic_config(), "0002_evidence_retention")
        assert "password_hash" in {column["name"] for column in inspect(engine).get_columns("vw_users")}
    finally:
        engine.dispose()


def test_m1_1_downgrade_refuses_changed_email_verification_provenance(tmp_path, monkeypatch) -> None:
    database_url = f"sqlite+pysqlite:///{(tmp_path / 'identity-downgrade-verification.sqlite3').as_posix()}"
    _install_to_0002(database_url, monkeypatch)
    engine = create_engine(database_url)
    try:
        user_id, now = _seed_user(
            engine,
            email="verified-owner@example.com",
            oidc_issuer="https://accounts.google.com",
            oidc_subject="verified-google-subject",
        )
        command.upgrade(_alembic_config(), "head")
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE vw_users SET email_verified_at = :verified_at WHERE id = :user_id"),
                {"verified_at": now + timedelta(minutes=5), "user_id": user_id},
            )
        with pytest.raises(RuntimeError, match="verificações de e-mail não representadas"):
            command.downgrade(_alembic_config(), "0002_evidence_retention")
        assert "email_verified_at" in {column["name"] for column in inspect(engine).get_columns("vw_users")}
    finally:
        engine.dispose()


def test_m1_1_downgrade_refuses_external_identity_not_in_legacy_columns(tmp_path, monkeypatch) -> None:
    database_url = f"sqlite+pysqlite:///{(tmp_path / 'identity-downgrade-external.sqlite3').as_posix()}"
    _install_to_0002(database_url, monkeypatch)
    engine = create_engine(database_url)
    try:
        user_id, now = _seed_user(engine, email="external-owner@example.com")
        command.upgrade(_alembic_config(), "head")
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO vw_external_identities "
                    "(id,user_id,provider,issuer,subject,linked_at,created_at,updated_at) "
                    "VALUES (:id,:user_id,'google','https://accounts.google.com',"
                    "'new-google-identity',:now,:now,:now)"
                ),
                {"id": uuid4().hex, "user_id": user_id, "now": now},
            )
        with pytest.raises(RuntimeError, match="identidades externas que não podem ser reconstruídas"):
            command.downgrade(_alembic_config(), "0002_evidence_retention")
        assert "vw_external_identities" in inspect(engine).get_table_names()
    finally:
        engine.dispose()
