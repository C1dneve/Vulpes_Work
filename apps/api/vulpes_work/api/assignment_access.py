"""Compatibility import for HTTP adapters; policy lives in core.authorization."""
from vulpes_work.core.authorization import ensure_assignment_access

__all__ = ["ensure_assignment_access"]
