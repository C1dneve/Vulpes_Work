from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field, HttpUrl, StringConstraints
from typing_extensions import Annotated

from vulpes_work.core.schemas import APIModel

Slug = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class BootstrapIn(APIModel):
    token: str = Field(min_length=24, max_length=500)
    organization_name: ShortText
    organization_slug: Slug
    email: str = Field(min_length=5, max_length=320)
    full_name: ShortText
    # Optional only for the explicitly enabled legacy Bearer test adapter.
    # Normal browser/production bootstrap requires a real local password.
    password: str | None = Field(default=None, min_length=12, max_length=128)


class DevLoginIn(APIModel):
    email: str = Field(min_length=5, max_length=320)
    full_name: str = Field(default="Usuário de teste", max_length=160)


class InvitationIn(APIModel):
    email: str
    role: Literal["admin", "master", "master_delegated", "dev_team"]
    scope_type: Literal["organization", "community", "team"]
    scope_id: UUID | None = None


class RegisterIn(APIModel):
    email: str = Field(min_length=5, max_length=320)
    full_name: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=12, max_length=128)


class LoginIn(APIModel):
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class EmailTokenIn(APIModel):
    token: str = Field(min_length=32, max_length=128)


class ResendVerificationIn(APIModel):
    email: str = Field(min_length=5, max_length=320)


class ForgotPasswordIn(APIModel):
    email: str = Field(min_length=5, max_length=320)


class ResetPasswordIn(APIModel):
    token: str = Field(min_length=32, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class GoogleLinkStartIn(APIModel):
    password: str = Field(min_length=12, max_length=128)
