"""Create the frozen Vulpes Work pre-M1 schema and tenant isolation policies.

Revision ID: 0001_phase1_initial
Revises:
Create Date: 2026-12-03

IMPORTANT: This historical revision must not import the current ORM registry.
Its DDL is frozen in ``vulpes_work.migrations.baseline_0001``. Future model
changes belong in new, explicit Alembic revisions.
"""
from alembic import op
from sqlalchemy import text

from vulpes_work.migrations.baseline_0001 import (
    BASELINE_TABLE_NAMES,
    POSTGRESQL_DDL,
    SQLITE_DDL,
    TENANT_TABLE_NAMES,
)

revision = "0001_phase1_initial"
down_revision = None
branch_labels = None
depends_on = None


# Frozen to the global identity tables that existed in the original baseline.
GLOBAL_RUNTIME_TABLES = ("vw_users", "vw_user_sessions", "vw_bootstrap_state")


def upgrade() -> None:
    bind = op.get_bind()
    dialect_name = bind.dialect.name
    if dialect_name == "postgresql":
        statements = POSTGRESQL_DDL
    elif dialect_name == "sqlite":
        statements = SQLITE_DDL
    else:
        raise RuntimeError(f"Dialeto não suportado pela baseline 0001: {dialect_name}")

    # Do not import the live declarative metadata here: this exact historical schema must stay
    # stable even when the current application models evolve.
    for statement in statements:
        op.execute(statement)

    if dialect_name != "postgresql":
        return

    # Runtime and worker roles are created without LOGIN here; the Compose init
    # script assigns runtime passwords before migrations run. Existing roles are
    # left intact.
    op.execute(text("""
    DO $$ BEGIN
      IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vulpes_runtime') THEN
        CREATE ROLE vulpes_runtime NOLOGIN;
      END IF;
      IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vulpes_worker') THEN
        CREATE ROLE vulpes_worker NOLOGIN;
      END IF;
    END $$;
    """))
    op.execute("GRANT USAGE ON SCHEMA public TO vulpes_runtime, vulpes_worker")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO vulpes_runtime")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO vulpes_worker")
    op.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO vulpes_runtime, vulpes_worker")

    # Tenant tables are deny-by-default whenever app.tenant_id is absent or malformed.
    for table_name in TENANT_TABLE_NAMES:
        op.execute(f'ALTER TABLE "{table_name}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table_name}" FORCE ROW LEVEL SECURITY')
        policy = f"p_{table_name}_tenant_runtime"
        op.execute(f'''CREATE POLICY "{policy}" ON "{table_name}" FOR ALL TO vulpes_runtime
            USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)
            WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)''')
        if table_name == "vw_outbox_jobs":
            op.execute('''CREATE POLICY "p_vw_outbox_jobs_worker_queue" ON "vw_outbox_jobs"
                FOR ALL TO vulpes_worker USING (true) WITH CHECK (true)''')
        else:
            worker_policy = f"p_{table_name}_tenant_worker"
            op.execute(f'''CREATE POLICY "{worker_policy}" ON "{table_name}" FOR ALL TO vulpes_worker
                USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)
                WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)''')

    # Before selecting an organization, an authenticated user may enumerate only
    # their own active memberships. The API sets app.user_id from the validated
    # server-side session.
    op.execute('''CREATE POLICY "p_vw_organization_memberships_self_read" ON "vw_organization_memberships"
        FOR SELECT TO vulpes_runtime
        USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid AND status = 'active')''')

    # Global identity/bootstrap tables are available to the API runtime only.
    for table_name in GLOBAL_RUNTIME_TABLES:
        op.execute(f'ALTER TABLE "{table_name}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table_name}" FORCE ROW LEVEL SECURITY')
        op.execute(f'''CREATE POLICY "p_{table_name}_runtime" ON "{table_name}" FOR ALL TO vulpes_runtime
            USING (true) WITH CHECK (true)''')
    op.execute('ALTER TABLE "vw_organizations" ENABLE ROW LEVEL SECURITY')
    op.execute('ALTER TABLE "vw_organizations" FORCE ROW LEVEL SECURITY')
    op.execute('''CREATE POLICY "p_vw_organizations_runtime" ON "vw_organizations" FOR ALL TO vulpes_runtime
        USING (id = nullif(current_setting('app.tenant_id', true), '')::uuid)
        WITH CHECK (id = nullif(current_setting('app.tenant_id', true), '')::uuid)''')
    op.execute('''CREATE POLICY "p_vw_organizations_member_read" ON "vw_organizations" FOR SELECT TO vulpes_runtime
        USING (id IN (SELECT tenant_id FROM "vw_organization_memberships"
                      WHERE user_id = nullif(current_setting('app.user_id', true), '')::uuid AND status = 'active'))''')
    op.execute('''CREATE POLICY "p_vw_organizations_worker" ON "vw_organizations" FOR SELECT TO vulpes_worker
        USING (true)''')
    op.execute('ALTER TABLE "vw_worker_heartbeats" ENABLE ROW LEVEL SECURITY')
    op.execute('ALTER TABLE "vw_worker_heartbeats" FORCE ROW LEVEL SECURITY')
    op.execute('''CREATE POLICY "p_vw_worker_heartbeats_runtime_read" ON "vw_worker_heartbeats" FOR SELECT TO vulpes_runtime
        USING (true)''')
    op.execute('''CREATE POLICY "p_vw_worker_heartbeats_worker" ON "vw_worker_heartbeats" FOR ALL TO vulpes_worker
        USING (true) WITH CHECK (true)''')


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table_name in TENANT_TABLE_NAMES:
            if table_name == "vw_outbox_jobs":
                op.execute('DROP POLICY IF EXISTS "p_vw_outbox_jobs_worker_queue" ON "vw_outbox_jobs"')
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_tenant_runtime" ON "{table_name}"')
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_tenant_worker" ON "{table_name}"')
            op.execute(f'ALTER TABLE "{table_name}" DISABLE ROW LEVEL SECURITY')
        op.execute('DROP POLICY IF EXISTS "p_vw_organization_memberships_self_read" ON "vw_organization_memberships"')
        op.execute('DROP POLICY IF EXISTS "p_vw_organizations_member_read" ON "vw_organizations"')
        for table_name in (*GLOBAL_RUNTIME_TABLES, "vw_organizations", "vw_worker_heartbeats"):
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_runtime" ON "{table_name}"')
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_worker" ON "{table_name}"')
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_runtime_read" ON "{table_name}"')
            op.execute(f'ALTER TABLE "{table_name}" DISABLE ROW LEVEL SECURITY')

    # Reverse topological order preserves foreign-key dependencies without
    # consulting the current ORM metadata.
    for table_name in reversed(BASELINE_TABLE_NAMES):
        op.execute(f'DROP TABLE IF EXISTS "{table_name}"')
