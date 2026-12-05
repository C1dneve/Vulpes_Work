from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field, HttpUrl, StringConstraints
from typing_extensions import Annotated

from vulpes_work.core.schemas import APIModel

Slug = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class IntegrationIn(APIModel):
    provider: Literal["jira", "github"]
    display_name: ShortText
    base_url: str | None = None
    external_instance_id: str | None = None
    credentials: dict[str, str] | None = Field(default=None, min_length=1, max_length=20)


class IntegrationCredentialsIn(APIModel):
    credentials: dict[str, str] = Field(min_length=1, max_length=20)
