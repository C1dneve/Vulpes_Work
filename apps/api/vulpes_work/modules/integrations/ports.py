from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol


@dataclass(frozen=True, slots=True)
class JiraIssue:
    instance_id: str
    issue_id: str
    issue_key: str
    summary: str
    description: str
    status: str
    updated_at: datetime

@dataclass(frozen=True, slots=True)
class GitHubSuggestion:
    kind: str
    external_id: str
    title: str
    url: str
    metadata: dict[str, Any]

class JiraGateway(Protocol):
    def list_issues(self, project_key: str | None = None, since: datetime | None = None) -> list[JiraIssue]: ...
    def transition_issue(self, instance_id: str, issue_id: str, target_status: str, idempotency_key: str) -> bool: ...
    def get_issue_status(self, instance_id: str, issue_id: str) -> str | None: ...

class GitHubGateway(Protocol):
    def suggest(self, query: str) -> list[GitHubSuggestion]: ...
