"""Add persistent global rate-limit storage for local identity flows.

Revision ID: 0004_identity_rate_limits
Revises: 0003_global_identity_models
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_identity_rate_limits"
down_revision = "0003_global_identity_models"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vw_identity_rate_limits",
        sa.Column("scope", sa.String(length=64), nullable=False),
        sa.Column("key_digest", sa.String(length=64), nullable=False),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("scope", "key_digest", name="pk_vw_identity_rate_limits"),
        sa.CheckConstraint("count >= 1", name="ck_vw_identity_rate_limits_count_positive"),
        sa.CheckConstraint("length(key_digest) = 64", name="ck_vw_identity_rate_limits_digest_length"),
    )
    op.create_index(
        "ix_vw_identity_rate_limits_expires_at",
        "vw_identity_rate_limits",
        ["expires_at"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "vw_identity_rate_limits" TO vulpes_runtime'
        )
        op.execute('ALTER TABLE "vw_identity_rate_limits" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "vw_identity_rate_limits" FORCE ROW LEVEL SECURITY')
        op.execute(
            '''CREATE POLICY "p_vw_identity_rate_limits_runtime" ON "vw_identity_rate_limits"
               FOR ALL TO vulpes_runtime USING (true) WITH CHECK (true)'''
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute('DROP POLICY IF EXISTS "p_vw_identity_rate_limits_runtime" ON "vw_identity_rate_limits"')
    op.drop_index("ix_vw_identity_rate_limits_expires_at", table_name="vw_identity_rate_limits")
    op.drop_table("vw_identity_rate_limits")
