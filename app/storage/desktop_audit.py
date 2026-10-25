"""Desktop audit writer bound to the process log path."""

from __future__ import annotations

from pathlib import Path

from app.storage.audit import get_runtime_source_context, write_audit_event as _write_audit_event

_AUDIT_LOG_FILE = Path("logs/audit_activity.log")


def configure_audit_log(path: str | Path) -> None:
    global _AUDIT_LOG_FILE
    _AUDIT_LOG_FILE = Path(path)


def write_audit_event(
    actor,
    action,
    resource="*",
    outcome="success",
    details=None,
    auth_provider="local",
    source_context=None,
) -> None:
    _write_audit_event(
        audit_log_file=str(_AUDIT_LOG_FILE),
        actor=actor,
        action=action,
        resource=resource,
        outcome=outcome,
        details=details,
        auth_provider=auth_provider,
        source_context=source_context,
    )


__all__ = ["configure_audit_log", "get_runtime_source_context", "write_audit_event"]
