"""Introduce global identity persistence on the existing legacy user table.

Revision ID: 0003_global_identity_models
Revises: 0002_evidence_retention

The migration deliberately evolves vw_users instead of creating a parallel user
catalog. It keeps the legacy OIDC columns and copies their trusted Google pairs
into vw_external_identities. Email collisions and inconsistent legacy OIDC rows
abort before any schema/data mutation.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect, text

revision = "0003_global_identity_models"
down_revision = "0002_evidence_retention"
branch_labels = None
depends_on = None

_GOOGLE_ISSUERS = {"https://accounts.google.com", "accounts.google.com"}
_NEW_GLOBAL_TABLES = (
    "vw_external_identities",
    "vw_email_verifications",
    "vw_password_resets",
)


def _as_datetime(value: datetime | str | None) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value)
    raise RuntimeError("M1.1 interrompido: timestamp legado obrigatório está ausente")


def _as_utc_datetime(value: datetime | str | None) -> datetime:
    """Compare timestamps consistently across PostgreSQL and SQLite adapters."""
    parsed = _as_datetime(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _preflight(bind: sa.Connection) -> list[sa.Row]:
    """Validate legacy values before changing schema or normalizing email."""
    empty_emails = bind.execute(
        text("SELECT id FROM vw_users WHERE email IS NULL OR length(trim(email)) = 0 LIMIT 10")
    ).all()
    if empty_emails:
        raise RuntimeError(
            "M1.1 interrompido: existem contas com e-mail vazio; corrija os registros antes da migration"
        )

    collisions = bind.execute(
        text(
            "SELECT lower(trim(email)) AS normalized_email, count(*) AS total "
            "FROM vw_users GROUP BY lower(trim(email)) HAVING count(*) > 1"
        )
    ).all()
    if collisions:
        details = ", ".join(f"{row.normalized_email!r} ({row.total} contas)" for row in collisions[:10])
        raise RuntimeError(
            "M1.1 interrompido: colisões de e-mail após normalização; "
            f"nenhuma conta foi escolhida ou mesclada automaticamente: {details}"
        )

    identities = bind.execute(
        text(
            "SELECT id, oidc_issuer, oidc_subject, created_at, updated_at "
            "FROM vw_users WHERE oidc_issuer IS NOT NULL OR oidc_subject IS NOT NULL ORDER BY id"
        )
    ).all()
    for row in identities:
        issuer = (row.oidc_issuer or "").strip()
        subject = (row.oidc_subject or "").strip()
        if not issuer or not subject:
            raise RuntimeError(
                f"M1.1 interrompido: conta {row.id} possui issuer/subject OIDC incompleto; "
                "a migration não descartará nem completará a identidade por inferência"
            )
        if issuer not in _GOOGLE_ISSUERS:
            raise RuntimeError(
                f"M1.1 interrompido: issuer legado {issuer!r} da conta {row.id} "
                "não corresponde aos issuers Google suportados; revise manualmente"
            )
    return identities


def _create_identity_tables() -> None:
    op.create_table(
        "vw_external_identities",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("issuer", sa.String(length=500), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("linked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("provider", "issuer", "subject", name="uq_vw_external_identity_subject"),
        sa.CheckConstraint("provider in ('google')", name="ck_vw_external_identity_provider"),
        sa.CheckConstraint("length(trim(issuer)) > 0", name="ck_vw_external_identity_issuer"),
        sa.CheckConstraint("length(trim(subject)) > 0", name="ck_vw_external_identity_subject"),
    )
    op.create_index("ix_vw_external_identities_user_id", "vw_external_identities", ["user_id"])

    for table_name, constraint_name, index_name in (
        (
            "vw_email_verifications",
            "ck_vw_email_verification_token_hash_length",
            "uq_vw_email_verifications_active_user",
        ),
        (
            "vw_password_resets",
            "ck_vw_password_reset_token_hash_length",
            "uq_vw_password_resets_active_user",
        ),
    ):
        op.create_table(
            table_name,
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("vw_users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("length(token_hash) = 64", name=constraint_name),
        )
        op.create_index(f"ix_{table_name}_user_id", table_name, ["user_id"])
        op.create_index(
            index_name,
            table_name,
            ["user_id"],
            unique=True,
            postgresql_where=sa.text("consumed_at IS NULL AND revoked_at IS NULL"),
            sqlite_where=sa.text("consumed_at IS NULL AND revoked_at IS NULL"),
        )


def _apply_postgresql_security() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    # Identity data is globally scoped but must remain accessible only to the
    # API runtime. The background worker receives no grants or RLS policy.
    for table_name in _NEW_GLOBAL_TABLES:
        op.execute(
            f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "{table_name}" TO vulpes_runtime'
        )
        op.execute(f'ALTER TABLE "{table_name}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table_name}" FORCE ROW LEVEL SECURITY')
        op.execute(
            f'''CREATE POLICY "p_{table_name}_runtime" ON "{table_name}"
                FOR ALL TO vulpes_runtime USING (true) WITH CHECK (true)'''
        )


def upgrade() -> None:
    bind = op.get_bind()
    legacy_identities = _preflight(bind)

    # Keep the legacy email field usable by Organization-era code, while
    # canonicalizing it and deriving a generated, indexed normalization key.
    bind.execute(text("UPDATE vw_users SET email = lower(trim(email))"))
    op.add_column(
        "vw_users",
        sa.Column(
            "email_normalized",
            sa.String(length=320),
            sa.Computed("lower(trim(email))"),
            nullable=False,
        ),
    )
    op.add_column("vw_users", sa.Column("password_hash", sa.String(length=255), nullable=True))
    op.add_column(
        "vw_users",
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("uq_vw_users_email_normalized", "vw_users", ["email_normalized"], unique=True)

    # Existing sessions have no reliable historic activity timestamp or
    # absolute deadline. Use the original creation time and never extend the
    # old effective expiry during migration.
    op.add_column(
        "vw_user_sessions",
        sa.Column("absolute_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "vw_user_sessions",
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
    )
    bind.execute(
        text(
            "UPDATE vw_user_sessions SET absolute_expires_at = expires_at, "
            "last_activity_at = created_at"
        )
    )
    with op.batch_alter_table("vw_user_sessions") as batch_op:
        batch_op.alter_column(
            "absolute_expires_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
        )
        batch_op.alter_column(
            "last_activity_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
        )
        batch_op.create_check_constraint(
            "ck_vw_user_session_expiry_order",
            "expires_at <= absolute_expires_at",
        )
    op.create_index(
        "ix_vw_user_sessions_absolute_expires_at",
        "vw_user_sessions",
        ["absolute_expires_at"],
    )

    _create_identity_tables()

    # Legacy OIDC identities can only be trusted as Google: the previous OIDC
    # client rejected every other issuer and required email_verified=true.
    # The issuer/subject columns stay in place for rolling compatibility.
    identity_table = sa.table(
        "vw_external_identities",
        sa.column("id", sa.Uuid(as_uuid=True)),
        sa.column("user_id", sa.Uuid(as_uuid=True)),
        sa.column("provider", sa.String(32)),
        sa.column("issuer", sa.String(500)),
        sa.column("subject", sa.String(255)),
        sa.column("linked_at", sa.DateTime(timezone=True)),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    for row in legacy_identities:
        linked_at = _as_datetime(row.updated_at or row.created_at)
        bind.execute(
            identity_table.insert().values(
                id=uuid4(),
                user_id=row.id if isinstance(row.id, UUID) else UUID(str(row.id)),
                provider="google",
                issuer=row.oidc_issuer.strip(),
                subject=row.oidc_subject.strip(),
                linked_at=linked_at,
                created_at=linked_at,
                updated_at=linked_at,
            )
        )
        bind.execute(
            text(
                "UPDATE vw_users SET email_verified_at = COALESCE(email_verified_at, :verified_at) "
                "WHERE id = :user_id"
            ),
            {"verified_at": linked_at, "user_id": row.id},
        )

    _apply_postgresql_security()


def _assert_downgrade_safe(bind: sa.Connection) -> None:
    token_rows = sum(
        bind.execute(text(f'SELECT count(*) FROM "{table_name}"')).scalar_one()
        for table_name in ("vw_email_verifications", "vw_password_resets")
    )
    if token_rows:
        raise RuntimeError(
            "Downgrade 0003 bloqueado: há tokens de identidade; exporte/preserve os dados antes de reverter"
        )

    credential_rows = bind.execute(
        text("SELECT count(*) FROM vw_users WHERE password_hash IS NOT NULL")
    ).scalar_one()
    if credential_rows:
        raise RuntimeError(
            "Downgrade 0003 bloqueado: há credenciais locais; removê-las apagaria dados de autenticação"
        )

    unmatched_identities = bind.execute(
        text(
            "SELECT count(*) FROM vw_external_identities e "
            "LEFT JOIN vw_users u ON u.id = e.user_id "
            "WHERE u.id IS NULL OR e.provider <> 'google' "
            "OR e.issuer IS DISTINCT FROM trim(u.oidc_issuer) "
            "OR e.subject IS DISTINCT FROM trim(u.oidc_subject)"
        )
    ).scalar_one()
    if unmatched_identities:
        raise RuntimeError(
            "Downgrade 0003 bloqueado: existem identidades externas que não podem ser reconstruídas "
            "pelas colunas OIDC legadas"
        )

    verified_without_legacy_oidc = bind.execute(
        text(
            "SELECT count(*) FROM vw_users u WHERE u.email_verified_at IS NOT NULL "
            "AND NOT EXISTS (SELECT 1 FROM vw_external_identities e "
            "WHERE e.user_id = u.id AND e.provider = 'google' "
            "AND e.issuer = trim(u.oidc_issuer) AND e.subject = trim(u.oidc_subject))"
        )
    ).scalar_one()
    if verified_without_legacy_oidc:
        raise RuntimeError(
            "Downgrade 0003 bloqueado: há verificações de e-mail não representadas no legado"
        )

    verification_dates = bind.execute(
        text(
            "SELECT u.email_verified_at, e.linked_at FROM vw_users u "
            "JOIN vw_external_identities e ON e.user_id = u.id "
            "WHERE u.email_verified_at IS NOT NULL AND e.provider = 'google' "
            "AND e.issuer = trim(u.oidc_issuer) AND e.subject = trim(u.oidc_subject)"
        )
    ).all()
    if any(
        _as_utc_datetime(row.email_verified_at) != _as_utc_datetime(row.linked_at)
        for row in verification_dates
    ):
        raise RuntimeError(
            "Downgrade 0003 bloqueado: há verificações de e-mail não representadas no legado"
        )

    changed_sessions = bind.execute(
        text(
            "SELECT count(*) FROM vw_user_sessions "
            "WHERE absolute_expires_at <> expires_at OR last_activity_at <> created_at"
        )
    ).scalar_one()
    if changed_sessions:
        raise RuntimeError(
            "Downgrade 0003 bloqueado: sessões já possuem dados novos de expiração/atividade"
        )


def downgrade() -> None:
    bind = op.get_bind()
    _assert_downgrade_safe(bind)

    if bind.dialect.name == "postgresql":
        for table_name in _NEW_GLOBAL_TABLES:
            op.execute(f'DROP POLICY IF EXISTS "p_{table_name}_runtime" ON "{table_name}"')

    for table_name in ("vw_password_resets", "vw_email_verifications", "vw_external_identities"):
        op.drop_table(table_name)

    op.drop_index("ix_vw_user_sessions_absolute_expires_at", table_name="vw_user_sessions")
    with op.batch_alter_table("vw_user_sessions") as batch_op:
        batch_op.drop_constraint("ck_vw_user_session_expiry_order", type_="check")
        batch_op.drop_column("last_activity_at")
        batch_op.drop_column("absolute_expires_at")

    op.drop_index("uq_vw_users_email_normalized", table_name="vw_users")
    op.drop_column("vw_users", "email_verified_at")
    op.drop_column("vw_users", "password_hash")
    op.drop_column("vw_users", "email_normalized")
