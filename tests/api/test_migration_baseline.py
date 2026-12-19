from __future__ import annotations

import ast
import hashlib
from io import StringIO
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from vulpes_work.migrations.baseline_0001 import (
    BASELINE_COLUMN_NAMES,
    BASELINE_INDEX_NAMES,
    BASELINE_POSTGRESQL_DDL_SHA256,
    BASELINE_SQLITE_DDL_SHA256,
    BASELINE_TABLE_NAMES,
    POSTGRESQL_DDL,
    SQLITE_DDL,
    TENANT_TABLE_NAMES,
)

API_ROOT = Path(__file__).resolve().parents[2] / "apps" / "api"

def _ddl_hash(statements: tuple[str, ...]) -> str:
    return hashlib.sha256("\n;\n".join(statements).encode()).hexdigest()


def test_frozen_baseline_ddl_fingerprints_are_stable() -> None:
    assert _ddl_hash(POSTGRESQL_DDL) == BASELINE_POSTGRESQL_DDL_SHA256
    assert _ddl_hash(SQLITE_DDL) == BASELINE_SQLITE_DDL_SHA256
    assert len(BASELINE_TABLE_NAMES) == 36
    assert len(TENANT_TABLE_NAMES) == 31


def test_historical_revision_does_not_import_current_orm_registry() -> None:
    revision = (API_ROOT / "migrations" / "versions" / "0001_phase1_initial.py").read_text(encoding="utf-8")
    tree = ast.parse(revision)
    imports = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imports.update(
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    )
    assert "vulpes_work.core.db" not in imports
    assert "vulpes_work.core.model_registry" not in imports
    assert "vulpes_work.migrations.baseline_0001" in imports


def test_fresh_install_reproduces_frozen_baseline_and_0002_upgrade(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "fresh-baseline.sqlite3"
    database_url = f"sqlite+pysqlite:///{database_path.as_posix()}"
    monkeypatch.setenv("MIGRATION_DATABASE_URL", database_url)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "migrations"))

    command.upgrade(config, "0001_phase1_initial")

    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        actual_tables = set(inspector.get_table_names()) - {"alembic_version"}
        assert actual_tables == set(BASELINE_TABLE_NAMES)

        for table_name in BASELINE_TABLE_NAMES:
            actual_columns = tuple(column["name"] for column in inspector.get_columns(table_name))
            assert set(actual_columns) == set(BASELINE_COLUMN_NAMES[table_name]), table_name
            actual_indexes = {index["name"] for index in inspector.get_indexes(table_name)}
            assert actual_indexes == set(BASELINE_INDEX_NAMES[table_name]), table_name
    finally:
        engine.dispose()

    # Reproduce 0002 as the historical upgrade target, then validate the
    # sequential identity and persistent-rate-limit revisions.
    command.upgrade(config, "0002_evidence_retention")
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            version = connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
        assert version == "0002_evidence_retention"
        actual_tables = set(inspect(engine).get_table_names()) - {"alembic_version"}
        assert actual_tables == set(BASELINE_TABLE_NAMES)
    finally:
        engine.dispose()

    command.upgrade(config, "head")
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            version = connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
        assert version == "0005_sessions_csrf_audit"
        inspector = inspect(engine)
        actual_tables = set(inspector.get_table_names()) - {"alembic_version"}
        assert actual_tables == set(BASELINE_TABLE_NAMES) | {
            "vw_external_identities", "vw_email_verifications", "vw_password_resets",
            "vw_identity_rate_limits", "vw_identity_security_events",
        }
        user_columns = {column["name"]: column for column in inspector.get_columns("vw_users")}
        assert {"email_normalized", "password_hash", "email_verified_at"}.issubset(user_columns)
        assert user_columns["email_normalized"]["computed"] is not None
        session_columns = {column["name"] for column in inspector.get_columns("vw_user_sessions")}
        assert {"absolute_expires_at", "last_activity_at", "csrf_token_hash"}.issubset(session_columns)
    finally:
        engine.dispose()


def test_postgresql_offline_migration_contains_frozen_tables_and_rls(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv(
        "MIGRATION_DATABASE_URL",
        "postgresql+psycopg://unused:unused@127.0.0.1/vulpes",
    )
    buffer = StringIO()
    config = Config(str(API_ROOT / "alembic.ini"), output_buffer=buffer)
    config.set_main_option("script_location", str(API_ROOT / "migrations"))

    command.upgrade(config, "0001_phase1_initial", sql=True)
    generated_sql = buffer.getvalue()

    assert generated_sql.count("CREATE TABLE IF NOT EXISTS ") == len(BASELINE_TABLE_NAMES)
    assert generated_sql.count("CREATE POLICY") == 71
    assert generated_sql.count("ENABLE ROW LEVEL SECURITY") == 36
    assert "p_vw_organization_memberships_self_read" in generated_sql
    assert "p_vw_organizations_member_read" in generated_sql
