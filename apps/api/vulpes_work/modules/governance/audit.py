"""Cross-feature audit and notification writers owned by governance."""
from __future__ import annotations

from typing import Any
import uuid

from sqlalchemy.orm import Session

from vulpes_work.modules.governance.models import AuditEvent, Notification
from vulpes_work.modules.governance.repository import GovernanceRepository


def audit(session: Session, tenant_id: uuid.UUID, actor_id: uuid.UUID | None, action: str,
          resource_type: str, resource_id: str, request_id: str | None = None,
          metadata: dict[str, Any] | None = None) -> AuditEvent:
    event = AuditEvent(
        tenant_id=tenant_id, actor_id=actor_id, action=action,
        resource_type=resource_type, resource_id=str(resource_id),
        request_id=request_id, metadata_json=metadata or {},
    )
    GovernanceRepository(session).add_audit_event(event)
    return event


def notify(session: Session, tenant_id: uuid.UUID, user_id: uuid.UUID, event_type: str,
            title: str, body: str, resource_type: str | None = None,
            resource_id: str | None = None, group_key: str | None = None) -> Notification:
    item = Notification(
        tenant_id=tenant_id, user_id=user_id, event_type=event_type,
        title=title, body=body, resource_type=resource_type,
        resource_id=resource_id, group_key=group_key,
    )
    GovernanceRepository(session).add_notification(item)
    return item
