"""Resolve SMTP settings without requiring a plaintext password on disk.

Precedence for the password: environment → OS keyring → legacy file field.
Non-secret fields still live in ``data/email_config.json`` (gitignored).
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger("STDMS.Security.Smtp")

KEYRING_SERVICE = "SDA-v4-smtp"
ENV_PASSWORD = "MONITOR_SMTP_PASSWORD"
_SECRET_KEYS = frozenset({"smtp_password", "password"})


def public_email_config(config: dict[str, Any] | None) -> dict[str, Any]:
    """Return a JSON-safe copy with the password blanked."""
    out = dict(config or {})
    for key in _SECRET_KEYS:
        if key in out:
            out[key] = ""
    return out


def _keyring_get(username: str) -> str:
    user = (username or "").strip()
    if not user:
        return ""
    try:
        import keyring
    except Exception:
        return ""
    try:
        return str(keyring.get_password(KEYRING_SERVICE, user) or "")
    except Exception as exc:
        logger.debug("keyring get failed: %s", exc)
        return ""


def _keyring_set(username: str, password: str) -> bool:
    user = (username or "").strip()
    if not user or not password:
        return False
    try:
        import keyring
    except Exception:
        return False
    try:
        keyring.set_password(KEYRING_SERVICE, user, password)
        return True
    except Exception as exc:
        logger.warning("OS keyring unavailable; SMTP password not stored there (%s)", exc)
        return False


def resolve_smtp_password(username: str = "", file_password: str = "") -> tuple[str, str]:
    """Return ``(password, backend)`` where backend is env|keyring|file|missing."""
    env = (os.getenv(ENV_PASSWORD) or "").strip()
    if env:
        return env, "env"
    ring = _keyring_get(username)
    if ring:
        return ring, "keyring"
    legacy = (file_password or "").strip()
    if legacy:
        return legacy, "file"
    return "", "missing"


def load_email_config(path: str | Path) -> dict[str, Any]:
    target = Path(path)
    if not target.is_file():
        return {}
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.error("Error loading email config: %s", exc)
        return {}
    return raw if isinstance(raw, dict) else {}


def resolve_email_config(
    path: str | Path | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    config: dict[str, Any] = {}
    if path:
        config.update(load_email_config(path))
    if extra:
        config.update({k: v for k, v in extra.items() if v is not None})

    env_map = {
        "smtp_server": os.getenv("MONITOR_SMTP_SERVER"),
        "smtp_port": os.getenv("MONITOR_SMTP_PORT"),
        "smtp_username": os.getenv("MONITOR_SMTP_USERNAME"),
        "from_email": os.getenv("MONITOR_FROM_EMAIL"),
    }
    for key, value in env_map.items():
        if value is not None and str(value).strip():
            config[key] = str(value).strip()

    password, backend = resolve_smtp_password(
        str(config.get("smtp_username") or ""),
        str(config.get("smtp_password") or ""),
    )
    config["smtp_password"] = password
    config["password_backend"] = backend
    try:
        config["smtp_port"] = int(config.get("smtp_port", 587) or 587)
    except (TypeError, ValueError):
        config["smtp_port"] = 587
    return config


def save_email_config(path: str | Path, config: dict[str, Any]) -> dict[str, Any]:
    """Persist non-secrets to disk; never write the SMTP password to JSON (MVP B1).

    Password storage order: OS keyring when available, otherwise env ``MONITOR_SMTP_PASSWORD``.
    Saving always blanks any legacy plaintext password field on disk.
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    password = str(config.get("smtp_password") or "").strip()
    username = str(config.get("smtp_username") or "").strip()
    public = public_email_config(config)
    public["smtp_password"] = ""
    if password and _keyring_set(username, password):
        public["password_backend"] = "keyring"
    elif password:
        public["password_backend"] = "env_required"
        logger.warning(
            "SMTP password not written to %s (plaintext wipe). "
            "OS keyring unavailable — set %s or fix keyring.",
            target,
            ENV_PASSWORD,
        )
    else:
        public["password_backend"] = str(config.get("password_backend") or "missing")
    target.write_text(json.dumps(public, indent=2), encoding="utf-8")
    resolved = dict(public)
    resolved["smtp_password"] = password
    return resolved
