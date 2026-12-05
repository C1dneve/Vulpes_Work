from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CriterionParse:
    valid: bool
    given: str | None
    when: str | None
    then: str | None
    errors: tuple[str, ...]


_LABELS = {"given": r"given|dado|dada", "when": r"when|quando", "then": r"then|então|entao"}


def parse_given_when_then(markdown: str) -> CriterionParse:
    found: dict[str, str] = {}
    for key, labels in _LABELS.items():
        match = re.search(rf"(?im)^\s*(?:[-*]\s*)?(?:\*\*)?(?:{labels})(?:\*\*)?\s*:\s*(.+?)\s*$", markdown)
        if match:
            found[key] = match.group(1).strip()
    errors = tuple(f"Campo obrigatório ausente: {name}" for key, name in (("given", "Given/Dado"), ("when", "When/Quando"), ("then", "Then/Então")) if not found.get(key))
    return CriterionParse(not errors, found.get("given"), found.get("when"), found.get("then"), errors)
