from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field, HttpUrl, StringConstraints
from typing_extensions import Annotated

from vulpes_work.core.schemas import APIModel

Slug = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class AssignmentIn(APIModel):
    project_id: UUID
    team_id: UUID
    jira_connection_id: UUID
    instance_id: str
    issue_id: str
    issue_key: str
    title: ShortText
    description: str | None = None
    responsible_user_id: UUID | None = None
    participant_ids: list[UUID] = Field(default_factory=list)


class TransitionIn(APIModel):
    target_state: str
    justification: str | None = None


class CommentIn(APIModel):
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]


class CriterionIn(APIModel):
    title: ShortText
    markdown: Annotated[str, StringConstraints(min_length=1, max_length=20000)]
    required: bool = True
    source: Literal["jira", "vulpes", "template"] = "vulpes"


class EvidenceIn(APIModel):
    kind: Literal["text", "link"]
    value: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]


class SavedViewIn(APIModel):
    name: ShortText
    filters: dict[str, Any] = Field(default_factory=dict)
    is_default: bool = False
