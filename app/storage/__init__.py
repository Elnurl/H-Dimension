"""Storage helpers extracted from the desktop shell."""

from app.storage.desktop_audit import configure_audit_log, get_runtime_source_context, write_audit_event
from app.storage.jsonutil import to_json_compatible
from app.storage.telemetry_db import initialize_telemetry_database

__all__ = [
    "configure_audit_log",
    "get_runtime_source_context",
    "initialize_telemetry_database",
    "to_json_compatible",
    "write_audit_event",
]
