"""Pluggable auth provider configuration."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger("STDMS.Auth")

DEFAULT_AUTH_CONFIG: dict[str, Any] = {
    "provider": "local",
    "oidc": {
        "enabled": False,
        "issuer": "",
        "token_endpoint": "",
        "userinfo_endpoint": "",
        "client_id": "",
        "client_secret": "",
        "scope": "openid profile email",
        "username_claim": "preferred_username",
        "email_claim": "email",
        "role_claim": "roles",
        "role_mapping": {
            "admin": "admin",
            "analyst": "analyst",
            "viewer": "viewer",
        },
        "default_role": "viewer",
    },
}


def load_auth_config(auth_config_file: str | Path | None = None) -> dict[str, Any]:
    path = Path(auth_config_file or "config/auth_config.json")
    default = json.loads(json.dumps(DEFAULT_AUTH_CONFIG))
    if not path.exists():
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(default, indent=2), encoding="utf-8")
        except Exception as exc:
            logger.error("Failed to create auth config: %s", exc)
        return default
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            merged = default.copy()
            merged.update(loaded)
            merged["oidc"] = {**default["oidc"], **loaded.get("oidc", {})}
            return merged
    except Exception as exc:
        logger.error("Failed to load auth config: %s", exc)
    return default
