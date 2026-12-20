"""Add CSRF synchronizer hash and global identity security audit events.

Revision ID: 0005_sessions_csrf_audit
Revises: 0004_identity_rate_limits
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_sessions_csrf_audit"
down_revision = "0004_identity_rate_limits"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("vw_user_sessions") as batch:
            batch.add_column(sa.Column("csrf_token_hash", sa.String(length=64), nullable=True))
            batch.create_check_constraint(
                "ck_vw_user_sessions_csrf_hash_length",
                "csrf_token_hash IS NULL OR length(csrf_token_hash) = 64",
            )
    else:
        op.add_column("vw_user_sessions", sa.Column("csrf_token_hash", sa.String(length=64), nullable=True))
        op.create_check_constraint(
            "ck_vw_user_sessions_csrf_hash_length", "vw_user_sessions",
            "csrf_token_hash IS NULL OR length(csrf_token_hash) = 64",
        )
    op.create_table(
        "vw_identity_security_events",
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=True),
        sa.Column("external_identity_id", sa.Uuid(), nullable=True),
        sa.Column("request_id", sa.String(length=36), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_vw_identity_security_events"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["vw_users.id"], ondelete="SET NULL",
            name="fk_vw_identity_security_events_user_id_vw_users",
        ),
    )
    op.create_index(
        "ix_vw_identity_security_events_user_created",
        "vw_identity_security_events", ["user_id", "created_at"],
    )
    op.create_index(
        "ix_vw_identity_security_events_type_created",
        "vw_identity_security_events", ["event_type", "created_at"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute('ALTER TABLE "vw_identity_security_events" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "vw_identity_security_events" FORCE ROW LEVEL SECURITY')
        op.execute('''CREATE POLICY "p_vw_identity_security_events_runtime"
                      ON "vw_identity_security_events" FOR ALL TO vulpes_runtime
                      USING (true) WITH CHECK (true)''')
        op.execute('GRANT SELECT, INSERT ON TABLE "vw_identity_security_events" TO vulpes_runtime')
        op.execute('REVOKE ALL ON TABLE "vw_identity_security_events" FROM vulpes_worker')
        op.execute('GRANT SELECT, UPDATE ON TABLE "vw_user_sessions" TO vulpes_runtime')
        # Worker jobs do not authenticate browser sessions and must not read or
        # mutate session hashes, CSRF digests, or revocation state.
        op.execute('REVOKE ALL ON TABLE "vw_user_sessions" FROM vulpes_worker')


def downgrade() -> None:
    op.drop_index("ix_vw_identity_security_events_type_created", table_name="vw_identity_security_events")
    op.drop_index("ix_vw_identity_security_events_user_created", table_name="vw_identity_security_events")
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS "p_vw_identity_security_events_runtime" ON "vw_identity_security_events"')
    op.drop_table("vw_identity_security_events")
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("vw_user_sessions") as batch:
            batch.drop_constraint("ck_vw_user_sessions_csrf_hash_length", type_="check")
            batch.drop_column("csrf_token_hash")
    else:
        op.drop_constraint("ck_vw_user_sessions_csrf_hash_length", "vw_user_sessions", type_="check")
        op.drop_column("vw_user_sessions", "csrf_token_hash")
