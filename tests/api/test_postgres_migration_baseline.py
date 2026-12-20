from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from vulpes_work.core.config import get_settings
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.core.security import create_session, resolve_session, token_hash
from vulpes_work.modules.identity.models import IdentitySecurityEvent, User, UserSession
from vulpes_work.modules.identity.rate_limit import PersistentRateLimiter
from vulpes_work.modules.identity.service import IdentityService

from vulpes_work.migrations.baseline_0001 import (
    BASELINE_COLUMN_NAMES,
    BASELINE_INDEX_NAMES,
    BASELINE_TABLE_NAMES,
    TENANT_TABLE_NAMES,
)

API_ROOT = Path(__file__).resolve().parents[2] / "apps" / "api"
POSTGRES_TEST_URL = os.getenv("M1_POSTGRES_TEST_URL")


@pytest.mark.skipif(not POSTGRES_TEST_URL, reason="M1_POSTGRES_TEST_URL não configurada")
def test_postgresql_fresh_install_schema_and_rls(monkeypatch) -> None:
    """Exercise the historical baseline and real PostgreSQL RLS on an isolated test DB.

    The test refuses to run against a database whose name does not end in ``_test`` and
    refuses to modify a database that already contains public tables.
    """
    assert POSTGRES_TEST_URL is not None
    database_url = make_url(POSTGRES_TEST_URL)
    if not database_url.database or not database_url.database.endswith("_test"):
        raise RuntimeError("M1_POSTGRES_TEST_URL deve apontar para um banco dedicado com sufixo _test")

    engine = create_engine(POSTGRES_TEST_URL, pool_pre_ping=True)
    config: Config | None = None
    try:
        with engine.begin() as connection:
            existing_tables = connection.execute(
                text(
                    "SELECT count(*) FROM pg_catalog.pg_tables "
                    "WHERE schemaname = 'public'"
                )
            ).scalar_one()
            if existing_tables:
                raise RuntimeError(
                    "O banco PostgreSQL de teste não está vazio; use um banco efêmero dedicado"
                )

        config = Config(str(API_ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(API_ROOT / "migrations"))
        monkeypatch.setenv("MIGRATION_DATABASE_URL", POSTGRES_TEST_URL)
        monkeypatch.delenv("DATABASE_URL", raising=False)
        # First prove the already-released baseline is reproducible and remains
        # exactly at 0002 before any M1.1 schema changes are applied.
        command.upgrade(config, "0002_evidence_retention")

        inspector = inspect(engine)
        actual_tables = set(inspector.get_table_names()) - {"alembic_version"}
        assert actual_tables == set(BASELINE_TABLE_NAMES)

        for table_name in BASELINE_TABLE_NAMES:
            actual_columns = {column["name"] for column in inspector.get_columns(table_name)}
            assert actual_columns == set(BASELINE_COLUMN_NAMES[table_name]), table_name
            actual_indexes = {
                index["name"]
                for index in inspector.get_indexes(table_name)
                if "duplicates_constraint" not in index
            }
            assert actual_indexes == set(BASELINE_INDEX_NAMES[table_name]), table_name

        with engine.connect() as connection:
            rls_state = connection.execute(
                text(
                    "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity "
                    "FROM pg_catalog.pg_class AS c "
                    "JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = 'public' AND c.relkind = 'r' "
                    "AND c.relname LIKE 'vw_%'"
                )
            ).all()
            assert len(rls_state) == len(BASELINE_TABLE_NAMES)
            assert all(row.relrowsecurity and row.relforcerowsecurity for row in rls_state)

            policy_count = connection.execute(
                text("SELECT count(*) FROM pg_catalog.pg_policies WHERE schemaname = 'public'")
            ).scalar_one()
            assert policy_count == 71

            runtime_role = connection.execute(
                text("SELECT rolcanlogin, rolbypassrls FROM pg_catalog.pg_roles WHERE rolname = 'vulpes_runtime'")
            ).one()
            worker_role = connection.execute(
                text("SELECT rolcanlogin, rolbypassrls FROM pg_catalog.pg_roles WHERE rolname = 'vulpes_worker'")
            ).one()
            assert runtime_role.rolcanlogin is False and runtime_role.rolbypassrls is False
            assert worker_role.rolcanlogin is False and worker_role.rolbypassrls is False

        # Seed two tenants with the same user. Only the selected tenant's preference
        # should be visible to the runtime role; writes into another tenant must fail.
        now = datetime.now(timezone.utc)
        user_id = uuid4()
        tenant_a, tenant_b = uuid4(), uuid4()
        membership_a, membership_b = uuid4(), uuid4()
        preference_a, preference_b = uuid4(), uuid4()
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO vw_users "
                    "(id, email, full_name, is_active, created_at, updated_at) "
                    "VALUES (:id, :email, 'M1 RLS test', true, :now, :now)"
                ),
                {"id": user_id, "email": f"{user_id}@example.test", "now": now},
            )
            for tenant_id, slug in ((tenant_a, "m1-rls-a"), (tenant_b, "m1-rls-b")):
                connection.execute(
                    text(
                        "INSERT INTO vw_organizations "
                        "(id, slug, name, is_active, created_at, updated_at) "
                        "VALUES (:id, :slug, :name, true, :now, :now)"
                    ),
                    {"id": tenant_id, "slug": slug, "name": slug, "now": now},
                )
            for tenant_id, membership_id in (
                (tenant_a, membership_a),
                (tenant_b, membership_b),
            ):
                connection.execute(
                    text(
                        "INSERT INTO vw_organization_memberships "
                        "(id, tenant_id, user_id, status, created_at, updated_at) "
                        "VALUES (:id, :tenant_id, :user_id, 'active', :now, :now)"
                    ),
                    {
                        "id": membership_id,
                        "tenant_id": tenant_id,
                        "user_id": user_id,
                        "now": now,
                    },
                )
            for tenant_id, preference_id, payload in (
                (tenant_a, preference_a, '{"tenant":"a"}'),
                (tenant_b, preference_b, '{"tenant":"b"}'),
            ):
                connection.execute(
                    text(
                        'INSERT INTO vw_user_preferences '
                        '(id, tenant_id, user_id, "key", value, created_at, updated_at) '
                        "VALUES (:id, :tenant_id, :user_id, 'rls-probe', CAST(:payload AS json), :now, :now)"
                    ),
                    {
                        "id": preference_id,
                        "tenant_id": tenant_id,
                        "user_id": user_id,
                        "payload": payload,
                        "now": now,
                    },
                )

        with engine.begin() as connection:
            connection.exec_driver_sql("SET LOCAL ROLE vulpes_runtime")
            connection.execute(
                text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                {"tenant_id": str(tenant_a)},
            )
            visible = connection.execute(
                text('SELECT id, value FROM vw_user_preferences WHERE "key" = \'rls-probe\'')
            ).all()
            assert len(visible) == 1
            assert visible[0].id == preference_a
            assert visible[0].value == {"tenant": "a"}

        with engine.begin() as connection:
            connection.exec_driver_sql("SET LOCAL ROLE vulpes_runtime")
            hidden = connection.execute(
                text('SELECT id FROM vw_user_preferences WHERE "key" = \'rls-probe\'')
            ).all()
            assert hidden == []

        with pytest.raises(DBAPIError):
            with engine.begin() as connection:
                connection.exec_driver_sql("SET LOCAL ROLE vulpes_runtime")
                connection.execute(
                    text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                    {"tenant_id": str(tenant_a)},
                )
                connection.execute(
                    text(
                        'INSERT INTO vw_user_preferences '
                        '(id, tenant_id, user_id, "key", value, created_at, updated_at) '
                        "VALUES (:id, :tenant_id, :user_id, 'rls-forbidden', '{}'::json, :now, :now)"
                    ),
                    {
                        "id": uuid4(),
                        "tenant_id": tenant_b,
                        "user_id": user_id,
                        "now": now,
                    },
                )

        with engine.begin() as connection:
            connection.exec_driver_sql("SET LOCAL ROLE vulpes_worker")
            hidden_users = connection.execute(text("SELECT id FROM vw_users")).all()
            assert hidden_users == []

        # Exercise the 0002 -> 0004 upgrade against populated legacy rows. This
        # is intentionally in the same integration test so CI validates both
        # fresh install and upgrade of an existing PostgreSQL database.
        session_id = uuid4()
        session_expiry = now + timedelta(hours=12)
        with engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE vw_users SET oidc_issuer = 'https://accounts.google.com', "
                    "oidc_subject = 'm1-1-postgres-google-subject', updated_at = :now "
                    "WHERE id = :user_id"
                ),
                {"now": now, "user_id": user_id},
            )
            connection.execute(
                text(
                    "INSERT INTO vw_user_sessions "
                    "(id,user_id,token_hash,expires_at,revoked_at,created_at,updated_at) "
                    "VALUES (:id,:user_id,:token_hash,:expires_at,NULL,:now,:now)"
                ),
                {
                    "id": session_id,
                    "user_id": user_id,
                    "token_hash": "d" * 64,
                    "expires_at": session_expiry,
                    "now": now,
                },
            )

        command.upgrade(config, "head")
        inspector = inspect(engine)
        new_identity_tables = {
            "vw_external_identities",
            "vw_email_verifications",
            "vw_password_resets",
        }
        assert new_identity_tables.issubset(set(inspector.get_table_names()))
        user_columns = {column["name"] for column in inspector.get_columns("vw_users")}
        assert {"email_normalized", "password_hash", "email_verified_at"}.issubset(user_columns)
        session_columns = {column["name"] for column in inspector.get_columns("vw_user_sessions")}
        assert {"absolute_expires_at", "last_activity_at", "csrf_token_hash"}.issubset(session_columns)

        with engine.connect() as connection:
            version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            assert version == "0005_sessions_csrf_audit"
            migrated_user = connection.execute(
                text(
                    "SELECT email_normalized, password_hash, email_verified_at "
                    "FROM vw_users WHERE id = :user_id"
                ),
                {"user_id": user_id},
            ).one()
            assert migrated_user.email_normalized == f"{user_id}@example.test"
            assert migrated_user.password_hash is None
            assert migrated_user.email_verified_at is not None
            migrated_identity = connection.execute(
                text(
                    "SELECT provider, issuer, subject FROM vw_external_identities "
                    "WHERE user_id = :user_id"
                ),
                {"user_id": user_id},
            ).one()
            assert (migrated_identity.provider, migrated_identity.issuer, migrated_identity.subject) == (
                "google", "https://accounts.google.com", "m1-1-postgres-google-subject"
            )
            migrated_session = connection.execute(
                text(
                    "SELECT expires_at, absolute_expires_at, last_activity_at, created_at "
                    "FROM vw_user_sessions WHERE id = :session_id"
                ),
                {"session_id": session_id},
            ).one()
            assert migrated_session.expires_at == migrated_session.absolute_expires_at
            assert migrated_session.last_activity_at == migrated_session.created_at

            identity_rls = connection.execute(
                text(
                    "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity "
                    "FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = 'public' AND c.relname IN "
                    "('vw_external_identities','vw_email_verifications','vw_password_resets')"
                )
            ).all()
            assert len(identity_rls) == len(new_identity_tables)
            assert all(row.relrowsecurity and row.relforcerowsecurity for row in identity_rls)
            policy_count_after_m1_3 = connection.execute(
                text("SELECT count(*) FROM pg_catalog.pg_policies WHERE schemaname = 'public'")
            ).scalar_one()
            assert policy_count_after_m1_3 == 76
            audit_rls = connection.execute(
                text(
                    "SELECT relrowsecurity, relforcerowsecurity FROM pg_catalog.pg_class "
                    "WHERE oid = 'vw_identity_security_events'::regclass"
                )
            ).one()
            assert audit_rls.relrowsecurity and audit_rls.relforcerowsecurity
            assert connection.execute(
                text("SELECT has_table_privilege('vulpes_runtime', 'vw_identity_security_events', 'INSERT')")
            ).scalar_one() is True
            assert connection.execute(
                text("SELECT has_table_privilege('vulpes_worker', 'vw_identity_security_events', 'SELECT')")
            ).scalar_one() is False
            assert connection.execute(
                text("SELECT has_table_privilege('vulpes_runtime', 'vw_user_sessions', 'SELECT')")
            ).scalar_one() is True
            assert connection.execute(
                text("SELECT has_table_privilege('vulpes_worker', 'vw_user_sessions', 'SELECT')")
            ).scalar_one() is False
            rate_limit_rls = connection.execute(
                text(
                    "SELECT relrowsecurity, relforcerowsecurity FROM pg_catalog.pg_class "
                    "WHERE oid = 'vw_identity_rate_limits'::regclass"
                )
            ).one()
            assert rate_limit_rls.relrowsecurity and rate_limit_rls.relforcerowsecurity
            assert connection.execute(
                text("SELECT has_table_privilege('vulpes_runtime', 'vw_identity_rate_limits', 'SELECT')")
            ).scalar_one() is True
            assert connection.execute(
                text("SELECT has_table_privilege('vulpes_worker', 'vw_identity_rate_limits', 'SELECT')")
            ).scalar_one() is False

            for table_name in new_identity_tables:
                assert connection.execute(
                    text("SELECT has_table_privilege('vulpes_runtime', :table_name, 'SELECT')"),
                    {"table_name": table_name},
                ).scalar_one() is True
                assert connection.execute(
                    text("SELECT has_table_privilege('vulpes_worker', :table_name, 'SELECT')"),
                    {"table_name": table_name},
                ).scalar_one() is False

        with engine.begin() as connection:
            connection.exec_driver_sql("SET LOCAL ROLE vulpes_runtime")
            visible_identities = connection.execute(
                text("SELECT subject FROM vw_external_identities WHERE subject = :subject"),
                {"subject": "m1-1-postgres-google-subject"},
            ).all()
            assert len(visible_identities) == 1

        # Exercise real server-side sessions using the runtime role: token and CSRF
        # values are hash-only, idle renewal stays below the absolute expiry, and
        # revocation/audit writes work without granting session access to worker.
        with Session(engine, expire_on_commit=False) as session:
            session.execute(text("SET LOCAL ROLE vulpes_runtime"))
            session_user = session.get(User, user_id)
            assert session_user is not None
            raw_session, raw_csrf, session_expires = create_session(session, session_user)
            session.flush()
            created_session = session.scalar(
                select(UserSession).where(UserSession.token_hash == token_hash(raw_session))
            )
            assert created_session is not None
            assert created_session.csrf_token_hash == token_hash(raw_csrf)
            assert raw_session not in created_session.token_hash
            assert raw_csrf not in created_session.csrf_token_hash
            created_session_id = created_session.id
            absolute_expiry = created_session.absolute_expires_at
            session.commit()

        with Session(engine, expire_on_commit=False) as session:
            session.execute(text("SET LOCAL ROLE vulpes_runtime"))
            renewed_result = resolve_session(
                session, raw_session, now=now + timedelta(minutes=6), renew=True,
            )
            assert renewed_result is not None and renewed_result[2] is True
            renewed_session = renewed_result[1]
            assert renewed_session.expires_at <= absolute_expiry
            assert renewed_session.last_activity_at == now + timedelta(minutes=6)
            IdentityService(session).logout_session(renewed_session)

        with Session(engine, expire_on_commit=False) as session:
            session.execute(text("SET LOCAL ROLE vulpes_runtime"))
            assert resolve_session(session, raw_session, renew=False) is None
            logout_event = session.scalar(select(IdentitySecurityEvent).where(
                IdentitySecurityEvent.user_id == user_id,
                IdentitySecurityEvent.event_type == "session.logout",
            ))
            assert logout_event is not None
            assert session.get(UserSession, created_session_id) is not None

        # Exercise the actual application upsert under concurrent PostgreSQL
        # sessions using the least-privilege runtime role. Every returned count
        # must be unique and sequential; this proves the counter is not a
        # per-process in-memory approximation.
        monkeypatch.setenv("VULPES_ENV", "test")
        monkeypatch.setenv("VULPES_SECRET_KEY", "postgres-test-secret-that-is-at-least-32-bytes")
        monkeypatch.setenv("IDENTITY_RATE_LIMIT_SECRET", "postgres-rate-limit-secret-that-is-at-least-32-bytes")
        get_settings.cache_clear()

        def consume_concurrent_rate_limit(_index: int) -> int:
            with Session(engine, expire_on_commit=False) as session:
                session.execute(text("SET LOCAL ROLE vulpes_runtime"))
                result = PersistentRateLimiter(session).consume(
                    "postgres_concurrency_probe", "shared-subject", limit=20, window_seconds=600,
                )
                return result.count

        with ThreadPoolExecutor(max_workers=8) as executor:
            observed_counts = list(executor.map(consume_concurrent_rate_limit, range(12)))
        assert sorted(observed_counts) == list(range(1, 13))
        with engine.connect() as connection:
            persisted_count = connection.execute(
                text(
                    "SELECT count FROM vw_identity_rate_limits "
                    "WHERE scope = 'postgres_concurrency_probe'"
                )
            ).scalar_one()
        assert persisted_count == 12
        get_settings.cache_clear()

        # The live session was renewed above, so its new activity/expiry values
        # cannot be represented by the legacy schema. PostgreSQL DDL and the
        # Alembic migration chain execute inside env.py's single transaction; a
        # failure in revision 0003 must roll back the earlier 0005/0004 downgrades.
        assert config is not None
        with pytest.raises(
            RuntimeError,
            match="Downgrade 0003 bloqueado: sessões já possuem dados novos de expiração/atividade",
        ):
            command.downgrade(config, "0002_evidence_retention")

        # The exception must leave the database at the original head, not at an
        # intermediate revision or with partially removed tables/columns/policies.
        after_rejected_downgrade = inspect(engine)
        intact_tables = set(after_rejected_downgrade.get_table_names())
        assert new_identity_tables.issubset(intact_tables)
        assert {"vw_identity_rate_limits", "vw_identity_security_events"}.issubset(intact_tables)
        intact_user_columns = {
            column["name"] for column in after_rejected_downgrade.get_columns("vw_users")
        }
        assert {"email_normalized", "password_hash", "email_verified_at"}.issubset(
            intact_user_columns
        )
        intact_session_columns = {
            column["name"] for column in after_rejected_downgrade.get_columns("vw_user_sessions")
        }
        assert {"absolute_expires_at", "last_activity_at", "csrf_token_hash"}.issubset(
            intact_session_columns
        )

        with engine.connect() as connection:
            version_after_rejected_downgrade = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            assert version_after_rejected_downgrade == "0005_sessions_csrf_audit"

            preserved_session = connection.execute(
                text(
                    "SELECT expires_at, absolute_expires_at, last_activity_at, created_at, "
                    "revoked_at, csrf_token_hash FROM vw_user_sessions WHERE id = :session_id"
                ),
                {"session_id": created_session_id},
            ).one()
            assert preserved_session.revoked_at is not None
            assert preserved_session.csrf_token_hash is not None
            assert (
                preserved_session.absolute_expires_at != preserved_session.expires_at
                or preserved_session.last_activity_at != preserved_session.created_at
            )

            preserved_identity = connection.execute(
                text(
                    "SELECT e.provider, e.issuer, e.subject, u.email_verified_at, e.linked_at "
                    "FROM vw_external_identities e JOIN vw_users u ON u.id = e.user_id "
                    "WHERE e.user_id = :user_id"
                ),
                {"user_id": user_id},
            ).one()
            assert (preserved_identity.provider, preserved_identity.issuer, preserved_identity.subject) == (
                "google", "https://accounts.google.com", "m1-1-postgres-google-subject"
            )
            assert preserved_identity.email_verified_at == preserved_identity.linked_at

            logout_event_count = connection.execute(
                text(
                    "SELECT count(*) FROM vw_identity_security_events "
                    "WHERE user_id = :user_id AND event_type = 'session.logout'"
                ),
                {"user_id": user_id},
            ).scalar_one()
            assert logout_event_count == 1

            policy_count_after_rejected_downgrade = connection.execute(
                text("SELECT count(*) FROM pg_catalog.pg_policies WHERE schemaname = 'public'")
            ).scalar_one()
            assert policy_count_after_rejected_downgrade == 76

    finally:
        engine.dispose()
        # The database is dedicated (_test) and was verified empty before this
        # test created any objects. Clean up the test-owned tables directly rather
        # than running the entire historical downgrade chain: 0002's legacy
        # downgrade overlaps tables already present in frozen 0001 and can leave
        # 0001's downgrade trying to alter a table that 0002 has just dropped.
        # CASCADE removes dependent indexes, sequences, constraints, and policies.
        if config is not None:
            cleanup_engine = create_engine(POSTGRES_TEST_URL, pool_pre_ping=True)
            try:
                with cleanup_engine.begin() as connection:
                    connection.exec_driver_sql(
                        """DO $$
                        DECLARE item record;
                        BEGIN
                            FOR item IN
                                SELECT tablename FROM pg_catalog.pg_tables
                                WHERE schemaname = 'public'
                            LOOP
                                EXECUTE 'DROP TABLE IF EXISTS public.' || quote_ident(item.tablename) || ' CASCADE';
                            END LOOP;
                        END $$;"""
                    )
            finally:
                cleanup_engine.dispose()

@pytest.mark.skipif(not POSTGRES_TEST_URL, reason="M1_POSTGRES_TEST_URL não configurada")
def test_postgresql_compatible_data_allows_downgrade_and_reupgrade(monkeypatch) -> None:
    """Prove um round-trip quando todos os dados M1 podem ser representados no legado.

    O cenário usa o banco descartável dedicado (_test), exige o schema public vazio
    ao iniciar e remove os objetos criados ao terminar. Não compartilha estado com
    o teste de autenticação real, que cobre o bloqueio de downgrade destrutivo.
    """
    assert POSTGRES_TEST_URL is not None
    database_url = make_url(POSTGRES_TEST_URL)
    if not database_url.database or not database_url.database.endswith("_test"):
        raise RuntimeError("M1_POSTGRES_TEST_URL deve apontar para um banco dedicado com sufixo _test")

    engine = create_engine(POSTGRES_TEST_URL, pool_pre_ping=True)
    config: Config | None = None
    try:
        with engine.begin() as connection:
            existing_tables = connection.execute(
                text(
                    "SELECT count(*) FROM pg_catalog.pg_tables "
                    "WHERE schemaname = 'public'"
                )
            ).scalar_one()
            if existing_tables:
                raise RuntimeError(
                    "O banco PostgreSQL de teste não está vazio; use um banco efêmero dedicado"
                )

        config = Config(str(API_ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(API_ROOT / "migrations"))
        monkeypatch.setenv("MIGRATION_DATABASE_URL", POSTGRES_TEST_URL)
        monkeypatch.delenv("DATABASE_URL", raising=False)
        command.upgrade(config, "0002_evidence_retention")

        now = datetime.now(timezone.utc)
        user_id = uuid4()
        legacy_session_id = uuid4()
        legacy_session_expiry = now + timedelta(hours=12)
        with engine.begin() as connection:
            # A identidade Google no legado é reconstruível pelas colunas OIDC.
            # Não são criadas credenciais locais nem tokens pendentes de identidade.
            connection.execute(
                text(
                    "INSERT INTO vw_users "
                    "(id, email, full_name, is_active, oidc_issuer, oidc_subject, created_at, updated_at) "
                    "VALUES (:id, :email, 'Safe downgrade test', true, "
                    "'https://accounts.google.com', 'safe-downgrade-google-subject', :now, :now)"
                ),
                {"id": user_id, "email": f"{user_id}@example.test", "now": now},
            )
            # A migration preenche absolute_expires_at=expires_at e
            # last_activity_at=created_at para esta sessão legada.
            connection.execute(
                text(
                    "INSERT INTO vw_user_sessions "
                    "(id,user_id,token_hash,expires_at,revoked_at,created_at,updated_at) "
                    "VALUES (:id,:user_id,:token_hash,:expires_at,NULL,:now,:now)"
                ),
                {
                    "id": legacy_session_id,
                    "user_id": user_id,
                    "token_hash": "e" * 64,
                    "expires_at": legacy_session_expiry,
                    "now": now,
                },
            )

        command.upgrade(config, "head")
        with engine.connect() as connection:
            upgraded_identity = connection.execute(
                text(
                    "SELECT e.provider, e.issuer, e.subject, e.linked_at, u.email_verified_at "
                    "FROM vw_external_identities e JOIN vw_users u ON u.id = e.user_id "
                    "WHERE e.user_id = :user_id"
                ),
                {"user_id": user_id},
            ).one()
            assert (upgraded_identity.provider, upgraded_identity.issuer, upgraded_identity.subject) == (
                "google", "https://accounts.google.com", "safe-downgrade-google-subject"
            )
            assert upgraded_identity.email_verified_at == upgraded_identity.linked_at
            local_credential = connection.execute(
                text("SELECT password_hash FROM vw_users WHERE id = :user_id"),
                {"user_id": user_id},
            ).scalar_one()
            assert local_credential is None
            for token_table in ("vw_email_verifications", "vw_password_resets"):
                pending_tokens = connection.execute(
                    text(f'SELECT count(*) FROM "{token_table}"')
                ).scalar_one()
                assert pending_tokens == 0
            upgraded_session = connection.execute(
                text(
                    "SELECT expires_at, absolute_expires_at, last_activity_at, created_at "
                    "FROM vw_user_sessions WHERE id = :session_id"
                ),
                {"session_id": legacy_session_id},
            ).one()
            assert upgraded_session.absolute_expires_at == upgraded_session.expires_at
            assert upgraded_session.last_activity_at == upgraded_session.created_at

        # Todos os dados são integralmente representáveis em 0002; a proteção
        # contra downgrade deve permitir a reversão sem descartar informação.
        command.downgrade(config, "0002_evidence_retention")
        downgraded_inspector = inspect(engine)
        downgraded_tables = set(downgraded_inspector.get_table_names())
        assert not {
            "vw_external_identities", "vw_email_verifications", "vw_password_resets",
            "vw_identity_rate_limits", "vw_identity_security_events",
        }.intersection(downgraded_tables)
        downgraded_user_columns = {
            column["name"] for column in downgraded_inspector.get_columns("vw_users")
        }
        assert not {"email_normalized", "password_hash", "email_verified_at"}.intersection(
            downgraded_user_columns
        )
        downgraded_session_columns = {
            column["name"] for column in downgraded_inspector.get_columns("vw_user_sessions")
        }
        assert not {"absolute_expires_at", "last_activity_at", "csrf_token_hash"}.intersection(
            downgraded_session_columns
        )
        with engine.connect() as connection:
            version_after_downgrade = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            assert version_after_downgrade == "0002_evidence_retention"
            legacy_user = connection.execute(
                text("SELECT oidc_issuer, oidc_subject FROM vw_users WHERE id = :user_id"),
                {"user_id": user_id},
            ).one()
            assert legacy_user.oidc_issuer == "https://accounts.google.com"
            assert legacy_user.oidc_subject == "safe-downgrade-google-subject"
            legacy_session = connection.execute(
                text("SELECT expires_at, created_at FROM vw_user_sessions WHERE id = :session_id"),
                {"session_id": legacy_session_id},
            ).one()
            assert legacy_session.expires_at == legacy_session_expiry
            assert legacy_session.created_at == now

        # O upgrade até head deve reconstruir a identidade e os metadados de
        # sessão de forma consistente, sem intervenção ou reparo manual.
        command.upgrade(config, "head")
        with engine.connect() as connection:
            version_after_reupgrade = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            assert version_after_reupgrade == "0005_sessions_csrf_audit"
            round_trip_identity = connection.execute(
                text(
                    "SELECT e.provider, e.issuer, e.subject, e.linked_at, u.email_verified_at "
                    "FROM vw_external_identities e JOIN vw_users u ON u.id = e.user_id "
                    "WHERE e.user_id = :user_id"
                ),
                {"user_id": user_id},
            ).one()
            assert (round_trip_identity.provider, round_trip_identity.issuer, round_trip_identity.subject) == (
                "google", "https://accounts.google.com", "safe-downgrade-google-subject"
            )
            assert round_trip_identity.email_verified_at == round_trip_identity.linked_at
            round_trip_session = connection.execute(
                text(
                    "SELECT expires_at, absolute_expires_at, last_activity_at, created_at "
                    "FROM vw_user_sessions WHERE id = :session_id"
                ),
                {"session_id": legacy_session_id},
            ).one()
            assert round_trip_session.absolute_expires_at == round_trip_session.expires_at
            assert round_trip_session.last_activity_at == round_trip_session.created_at

    finally:
        engine.dispose()
        if config is not None:
            cleanup_engine = create_engine(POSTGRES_TEST_URL, pool_pre_ping=True)
            try:
                with cleanup_engine.begin() as connection:
                    connection.exec_driver_sql(
                        """DO $$
                        DECLARE item record;
                        BEGIN
                            FOR item IN
                                SELECT tablename FROM pg_catalog.pg_tables
                                WHERE schemaname = 'public'
                            LOOP
                                EXECUTE 'DROP TABLE IF EXISTS public.' || quote_ident(item.tablename) || ' CASCADE';
                            END LOOP;
                        END $$;"""
                    )
            finally:
                cleanup_engine.dispose()
