"""Which addresses may receive operational alert email."""

from __future__ import annotations

_PLACEHOLDER_EMAIL_DOMAINS = frozenset({"example.com", "example.org", "example.net"})


def is_deliverable_alert_email(email: object) -> bool:
    address = str(email or "").strip()
    if not address or "@" not in address:
        return False
    domain = address.split("@", 1)[-1].strip().lower()
    return domain not in _PLACEHOLDER_EMAIL_DOMAINS
