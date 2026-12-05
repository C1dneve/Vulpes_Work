from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field, HttpUrl, StringConstraints
from typing_extensions import Annotated

from vulpes_work.core.schemas import APIModel

Slug = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class CommunityIn(APIModel):
    name: ShortText
    description: str | None = None


class ProjectIn(APIModel):
    community_id: UUID
    name: ShortText
    jira_project_key: str | None = Field(default=None, max_length=80)
    required_criteria: bool = True


class TeamIn(APIModel):
    community_id: UUID
    name: ShortText


class MembershipIn(APIModel):
    user_id: UUID
    status: Literal["active", "suspended", "removed"] = "active"


class RoleBindingIn(APIModel):
    user_id: UUID
    role: Literal["admin", "master", "master_delegated", "dev_team"]
    scope_type: Literal["organization", "community", "team"]
    scope_id: UUID | None = None
