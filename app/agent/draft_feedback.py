"""Operator Reject reason — storage lookup and proactive gating."""

from __future__ import annotations

import datetime
from typing import Any, Optional

DEFAULT_REJECT_SUPPRESS_HOURS = 48.0


def registry_from_host(host: Any) -> Any:
    """Resolve ModelRegistry from MainWindowToolHost or window-like host."""
    if host is None:
        return None
    window = getattr(host, "_window", None) or host
    return getattr(window, "model_registry", None)


def operator_reject_context_for_prompt(
    host: Any,
    *,
    limit: int = 12,
    within_hours: float = 168.0,
) -> str:
    """Markdown block for system prompt / monitor cycle."""
    registry = registry_from_host(host)
    if registry is None or not hasattr(registry, "get_recent_rejected_drafts"):
        return ""
    try:
        rows = registry.get_recent_rejected_drafts(
            limit=limit, within_hours=within_hours, require_reason=True
        )
    except Exception:
        return ""
    if not rows:
        return ""
    lines = [
        "Operator Reject reasons (learn from these — do not repeat dismissed proposals):",
    ]
    for row in rows:
        kind = row.get("kind") or "alert"
        tab = row.get("tab_id") or "—"
        msg = (row.get("proposed_message") or "")[:120]
        reason = (row.get("reject_reason") or "").strip()
        by = row.get("actioned_by") or "operator"
        if not reason:
            continue
        lines.append(
            f"- kind={kind} tab={tab} by={by}: “{reason}”"
            + (f" (was: {msg}…)" if msg else "")
        )
    if len(lines) <= 1:
        return ""
    lines.append(
        "Before propose_alert / propose_retrain / propose_start_monitoring for a tab, "
        "check whether a similar draft was rejected and honour the operator's reason."
    )
    return "\n".join(lines)


def proactive_suppressed_by_rejection(
    host: Any,
    tab_id: str,
    kind: str,
    *,
    within_hours: float = DEFAULT_REJECT_SUPPRESS_HOURS,
) -> bool:
    """True if operator recently rejected this tab+kind — skip repeating proactive draft."""
    registry = registry_from_host(host)
    if registry is None or not hasattr(registry, "count_recent_rejections"):
        return False
    try:
        n = registry.count_recent_rejections(
            tab_id=str(tab_id or ""),
            kind=str(kind or "alert").strip().lower() or "alert",
            within_hours=within_hours,
        )
        return int(n) > 0
    except Exception:
        return False