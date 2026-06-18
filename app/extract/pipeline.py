"""Extractor dispatch: choose heuristic and/or Claude based on configuration."""
from __future__ import annotations

import logging

from .. import config
from ..models import NoSchoolEvent
from . import heuristic

log = logging.getLogger(__name__)


def extract_events(
    text: str, start_year: int | None = None, end_year: int | None = None
) -> tuple[list[NoSchoolEvent], str]:
    """Extract events from calendar text.

    Returns ``(events, method)`` where method is the extractor that produced
    the result ("heuristic" or "claude").
    """
    mode = config.EXTRACTOR_MODE

    if mode == "claude" and config.claude_enabled():
        events = _try_claude(text)
        if events:
            return events, "claude"

    events = heuristic.extract(text, start_year, end_year)

    # In "auto" mode, fall back to Claude only when the heuristic finds nothing
    # (i.e. the source isn't in the dotted-leader legend format).
    if not events and config.claude_enabled():
        claude_events = _try_claude(text)
        if claude_events:
            return claude_events, "claude"

    return events, "heuristic"


def _try_claude(text: str) -> list[NoSchoolEvent]:
    try:
        from . import claude

        return claude.extract(text)
    except Exception as exc:  # pragma: no cover - network/SDK dependent
        log.warning("Claude extractor failed, falling back: %s", exc)
        return []
