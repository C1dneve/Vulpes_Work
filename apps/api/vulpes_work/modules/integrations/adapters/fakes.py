from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from vulpes_work.modules.integrations.ports import GitHubGateway, GitHubSuggestion, JiraGateway, JiraIssue


class FakeJiraGateway:
    """Development/test Jira adapter; deterministic and never performs network requests."""

    def __init__(self, issues: list[JiraIssue] | None = None) -> None:
        now = datetime.now(timezone.utc)
        self.issues = issues or [
            JiraIssue("fake-jira-instance", "10001", "VUL-1", "Criar tela de atribuição", "Given: usuário autorizado\nWhen: abrir atribuição\nThen: tela apresenta detalhes", "To Do", now),
            JiraIssue("fake-jira-instance", "10002", "VUL-2", "Validar critérios", "Given: critérios preenchidos\nWhen: enviar para revisão\nThen: revisão é criada", "In Progress", now),
        ]
        self.transitions: dict[str, str] = {}
        self.applied_keys: set[str] = set()

    def list_issues(self, project_key: str | None = None, since: datetime | None = None) -> list[JiraIssue]:
        return [issue for issue in self.issues if not project_key or issue.issue_key.startswith(project_key + "-")]

    def transition_issue(self, instance_id: str, issue_id: str, target_status: str, idempotency_key: str) -> bool:
        if idempotency_key in self.applied_keys:
            return True
        issue = next((item for item in self.issues if item.instance_id == instance_id and item.issue_id == issue_id), None)
        if issue is None:
            return False
        self.transitions[f"{instance_id}:{issue_id}"] = target_status
        self.applied_keys.add(idempotency_key)
        return True

    def get_issue_status(self, instance_id: str, issue_id: str) -> str | None:
        key = f"{instance_id}:{issue_id}"
        if key in self.transitions:
            return self.transitions[key]
        issue = next((item for item in self.issues if item.instance_id == instance_id and item.issue_id == issue_id), None)
        return issue.status if issue else None

class FakeGitHubGateway:
    """Development/test GitHub adapter; suggestions require explicit user confirmation."""

    def suggest(self, query: str) -> list[GitHubSuggestion]:
        return [
            GitHubSuggestion("pull_request", "PR-42", f"PR simulada relacionada a {query}", "https://example.invalid/pull/42", {"state": "open"}),
            GitHubSuggestion("commit", "abc123", f"Commit simulado relacionado a {query}", "https://example.invalid/commit/abc123", {"branch": "feature/demo"}),
        ]
