"""Add ClamAV evidence metadata and tenant-scoped retention governance.

Revision ID: 0002_evidence_retention
Revises: 0001_phase1_initial
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_evidence_retention"
down_revision = "0001_phase1_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    evidence_columns = {column["name"] for column in inspector.get_columns("vw_evidence")}
    assignment_columns = {column["name"] for column in inspector.get_columns("vw_assignments")}
    integration_columns = {column["name"] for column in inspector.get_columns("vw_integration_connections")}
    if "sha256" not in evidence_columns:
        op.add_column("vw_evidence", sa.Column("sha256", sa.String(length=64), nullable=True))
    if "scan_engine" not in evidence_columns:
        op.add_column("vw_evidence", sa.Column("scan_engine", sa.String(length=40), nullable=True))
    if "scan_error" not in evidence_columns:
        op.add_column("vw_evidence", sa.Column("scan_error", sa.String(length=240), nullable=True))
    if "verified_at" not in evidence_columns:
        op.add_column("vw_evidence", sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True))
    if "content_redacted_at" not in assignment_columns:
        op.add_column("vw_assignments", sa.Column("content_redacted_at", sa.DateTime(timezone=True), nullable=True))
    if "disabled_at" not in integration_columns:
        op.add_column("vw_integration_connections", sa.Column("disabled_at", sa.DateTime(timezone=True), nullable=True))

    if "vw_legal_holds" not in inspector.get_table_names():
        op.create_table(
            "vw_legal_holds",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("vw_organizations.id", ondelete="CASCADE"), nullable=False),
            sa.Column("category", sa.String(length=40), nullable=False),
            sa.Column("resource_type", sa.String(length=40), nullable=True),
            sa.Column("resource_id", sa.String(length=80), nullable=True),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("scope_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
            sa.Column("requested_by", sa.Uuid(as_uuid=True), sa.ForeignKey("vw_users.id"), nullable=False),
            sa.Column("approved_by", sa.Uuid(as_uuid=True), sa.ForeignKey("vw_users.id"), nullable=False),
            sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("review_due_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("status in ('active','released')", name="ck_vw_legal_hold_status"),
            sa.ForeignKeyConstraint(["tenant_id", "requested_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_legal_hold_requester"),
            sa.ForeignKeyConstraint(["tenant_id", "approved_by"], ["vw_organization_memberships.tenant_id", "vw_organization_memberships.user_id"], name="fk_vw_legal_hold_approver"),
        )
    if "ix_vw_legal_hold_scope" not in {index["name"] for index in inspect(bind).get_indexes("vw_legal_holds")}:
        op.create_index("ix_vw_legal_hold_scope", "vw_legal_holds", ["tenant_id", "category", "status", "resource_type", "resource_id"])

    if "vw_retention_executions" not in inspect(bind).get_table_names():
        op.create_table(
            "vw_retention_executions",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("vw_organizations.id", ondelete="CASCADE"), nullable=False),
            sa.Column("category", sa.String(length=40), nullable=False),
            sa.Column("idempotency_key", sa.String(length=200), nullable=False),
            sa.Column("state", sa.String(length=24), nullable=False, server_default="running"),
            sa.Column("records_examined", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("records_deleted", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("records_redacted", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("error_code", sa.String(length=80), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("tenant_id", "idempotency_key", name="uq_vw_retention_execution_idempotency"),
            sa.CheckConstraint("state in ('running','succeeded','partial_failure','failed')", name="ck_vw_retention_execution_state"),
        )
    if "ix_vw_retention_execution_created" not in {index["name"] for index in inspect(bind).get_indexes("vw_retention_executions")}:
        op.create_index("ix_vw_retention_execution_created", "vw_retention_executions", ["tenant_id", "created_at"])
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table_name in ("vw_legal_holds", "vw_retention_executions"):
            op.execute(f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "{table_name}" TO vulpes_runtime, vulpes_worker')
            op.execute(f'ALTER TABLE "{table_name}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table_name}" FORCE ROW LEVEL SECURITY')
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_tenant_runtime" ON "{table_name}"')
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_tenant_worker" ON "{table_name}"')
            op.execute(f'''CREATE POLICY "p_{table_name}_tenant_runtime" ON "{table_name}" FOR ALL TO vulpes_runtime
                USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)
                WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)''')
            op.execute(f'''CREATE POLICY "p_{table_name}_tenant_worker" ON "{table_name}" FOR ALL TO vulpes_worker
                USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)
                WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)''')


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table_name in ("vw_legal_holds", "vw_retention_executions"):
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_tenant_runtime" ON "{table_name}"')
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_tenant_worker" ON "{table_name}"')
    op.drop_index("ix_vw_retention_execution_created", table_name="vw_retention_executions")
    op.drop_table("vw_retention_executions")
    op.drop_index("ix_vw_legal_hold_scope", table_name="vw_legal_holds")
    op.drop_table("vw_legal_holds")
    op.drop_column("vw_integration_connections", "disabled_at")
    op.drop_column("vw_assignments", "content_redacted_at")
    op.drop_column("vw_evidence", "verified_at")
    op.drop_column("vw_evidence", "scan_error")
    op.drop_column("vw_evidence", "scan_engine")
    op.drop_column("vw_evidence", "sha256")
