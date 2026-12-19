from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError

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
        command.upgrade(config, "head")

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
            assert visible[0].value == '{"tenant": "a"}'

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

    finally:
        engine.dispose()
