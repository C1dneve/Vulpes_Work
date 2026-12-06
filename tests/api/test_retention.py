from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from vulpes_work.core.db import Base, build_engine
from vulpes_work.modules.governance.models import RetentionPolicy
from vulpes_work.modules.identity.models import (
    Organization,
    OrganizationMembership,
    User,
)
from vulpes_work.modules.governance.retention_service import (
    DEFAULT_RETENTION_DAYS, ensure_default_retention_policies,
)


def test_retention_defaults_are_seeded_per_organization_and_idempotent():
    engine = build_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        with Session(engine, autoflush=False, expire_on_commit=False) as db:
            organization = Organization(slug="retention-tenant", name="Retention Tenant")
            user = User(email="owner@retention.test", full_name="Retention Owner")
            db.add_all([organization, user])
            db.flush()
            db.add(OrganizationMembership(tenant_id=organization.id, user_id=user.id, status="active"))
            db.flush()
            assert ensure_default_retention_policies(db, organization.id, user.id) == len(DEFAULT_RETENTION_DAYS)
            db.commit()
            assert ensure_default_retention_policies(db, organization.id, user.id) == 0
            db.commit()
            policies = db.scalars(select(RetentionPolicy).where(RetentionPolicy.tenant_id == organization.id)).all()
            assert {item.category: item.retention_days for item in policies} == DEFAULT_RETENTION_DAYS
            assert all(item.approved_by == user.id and item.approved_at is not None for item in policies)
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
