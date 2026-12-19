from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class PlatformError(Exception):
    code: str
    message: str
    status_code: int = 400
    details: Any = None
    headers: dict[str, str] | None = None

    def __str__(self) -> str:
        return self.message
