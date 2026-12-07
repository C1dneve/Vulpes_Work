"""Composition helpers for selecting integration adapters per runtime environment.

Concrete adapters are selected here, at the application boundary. Application
services depend only on the gateway protocols defined in ``ports``.
"""
from __future__ import annotations

from vulpes_work.core.config import Settings
from vulpes_work.modules.integrations.adapters.fakes import FakeGitHubGateway, FakeJiraGateway
from vulpes_work.modules.integrations.ports import GitHubGateway, JiraGateway


def build_jira_gateway(settings: Settings) -> JiraGateway | None:
    """Return the configured Jira adapter, or ``None`` when no adapter exists."""
    if settings.fake_integrations:
        return FakeJiraGateway()
    return None


def build_github_gateway(settings: Settings) -> GitHubGateway | None:
    """Return the configured GitHub adapter, or ``None`` when no adapter exists."""
    if settings.fake_integrations:
        return FakeGitHubGateway()
    return None
