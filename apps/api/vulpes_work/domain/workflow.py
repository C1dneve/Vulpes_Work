from __future__ import annotations

from dataclasses import dataclass


STATES = {"draft", "assigned", "in_progress", "in_review", "changes_requested", "approved", "completed", "cancelled"}
TERMINAL = {"completed", "cancelled"}
TRANSITIONS: dict[str, set[str]] = {
    "draft": {"assigned", "cancelled"},
    "assigned": {"in_progress", "cancelled"},
    "in_progress": {"in_review", "cancelled"},
    "in_review": {"changes_requested", "approved"},
    "changes_requested": {"in_progress", "cancelled"},
    "approved": set(),  # Completion is only applied by the Jira confirmation handler.
    "completed": set(),
    "cancelled": set(),
}


@dataclass(frozen=True, slots=True)
class TransitionResult:
    from_state: str
    to_state: str


def transition(current: str, target: str) -> TransitionResult:
    if current not in STATES or target not in STATES:
        raise ValueError("Estado de atribuição inválido")
    if target not in TRANSITIONS[current]:
        raise ValueError(f"Transição não permitida: {current} -> {target}")
    return TransitionResult(current, target)


def complete_after_external_confirmation(current: str) -> TransitionResult:
    if current != "approved":
        raise ValueError("Atribuição só pode ser concluída depois de aprovação")
    return TransitionResult(current, "completed")
