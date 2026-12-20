from __future__ import annotations

import datetime
import json
import logging
import math
import os
import secrets
from pathlib import Path
from typing import Any

from app.alerts.email_policy import is_deliverable_alert_email
from app.auth.config import load_auth_config
from app.auth.providers import LocalAuthProvider, OIDCAuthProvider
from app.auth.security import SecurityUtils
from app.security.password_policy import PasswordPolicy
from app.storage.audit import get_runtime_source_context, write_audit_event as write_audit_to_file

logger = logging.getLogger("STDMS.Auth")


def _audit(audit_log_file: Path, **kwargs: Any) -> None:
    try:
        write_audit_to_file(audit_log_file=str(audit_log_file), **kwargs)
    except Exception as exc:
        logger.error("Failed to write audit event: %s", exc)


class UserManager:
    ROLES = {
        "admin": ["view_data", "import_data", "process_data", "manage_users", "configure_system", "train_models"],
        "analyst": ["view_data", "import_data", "process_data", "train_models"],
        "viewer": ["view_data", "import_data", "process_data"],
    }
    PERMISSION_MATRIX = {
        "view_data": {"*": ["admin", "analyst", "viewer"]},
        "import_data": {"*": ["admin", "analyst", "viewer"], "data_source:*": ["admin", "analyst"]},
        "process_data": {"*": ["admin", "analyst"]},
        "train_models": {"*": ["admin", "analyst"], "model:production": ["admin"]},
        "manage_users": {"*": ["admin"]},
        "configure_system": {"*": ["admin"]},
        "ack_alert": {"*": ["admin", "analyst"], "alert:*": ["admin", "analyst"]},
        "create_tab": {"*": ["admin", "analyst"], "tab:*": ["admin", "analyst"]},
        "delete_tab": {"tab:*": ["admin"], "*": ["admin"]},
    }
    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_MINUTES = 15
    MIN_PASSWORD_LENGTH = 12

    def __init__(
        self,
        user_db_file: Path | str | None = None,
        encryption_key_file: Path | str | None = None,
        auth_config: dict[str, Any] | None = None,
        *,
        data_dir: Path | str | None = None,
        audit_log_file: Path | str | None = None,
        auth_config_file: Path | str | None = None,
    ):
        self.user_db_file = Path(user_db_file or "data/users.json")
        self.encryption_key_file = Path(encryption_key_file or "keys/encryption_key.bin")
        self.data_dir = Path(data_dir) if data_dir is not None else self.user_db_file.parent
        self.audit_log_file = Path(audit_log_file or "logs/audit_activity.log")
        self.encryption_key = SecurityUtils.load_encryption_key(self.encryption_key_file)
        self.auth_config = auth_config if auth_config is not None else load_auth_config(auth_config_file)
        self.auth_providers = {
            "local": LocalAuthProvider(),
            "oidc": OIDCAuthProvider(),
        }
        self.users: dict[str, dict[str, Any]] = {}
        self.load_users()

    def _password_meets_policy(self, password: str) -> tuple[bool, str]:
        return PasswordPolicy(min_length=self.MIN_PASSWORD_LENGTH).validate(password)

    def _generate_bootstrap_password(self) -> str:
        return f"Tmp!{secrets.token_urlsafe(10)}A9"

    def _create_bootstrap_admin(self, reason: str = "initial setup") -> None:
        bootstrap_password = self._generate_bootstrap_password()
        self.users = {
            "admin": {
                "password": SecurityUtils.hash_password(bootstrap_password).hex(),
                "role": "admin",
                "email": "",
                "auth_provider": "local",
                "password_change_required": True,
                "failed_attempts": 0,
                "lockout_until": None,
                "last_password_change": None,
            }
        }
        self.save_users()
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            bootstrap_file = self.data_dir / "bootstrap_admin_password.txt"
            bootstrap_file.write_text(
                "dimension - Initial Admin Credentials\n"
                "------------------------------------------------------------\n"
                f"Reason: {reason}\n"
                "Username: admin\n"
                f"Temporary Password: {bootstrap_password}\n\n"
                "IMPORTANT:\n"
                "- This password is temporary and must be changed at first login.\n"
                "- Delete this file after successful password change.\n",
                encoding="utf-8",
            )
            logger.warning("Bootstrap admin credentials written to %s", bootstrap_file)
        except Exception as exc:
            logger.error("Failed to write bootstrap admin password file: %s", exc)

    def _ensure_user_defaults(self) -> None:
        changed = False
        for username, user in self.users.items():
            if "failed_attempts" not in user:
                user["failed_attempts"] = 0
                changed = True
            if "lockout_until" not in user:
                user["lockout_until"] = None
                changed = True
            if "password_change_required" not in user:
                user["password_change_required"] = False
                changed = True
            if "last_password_change" not in user:
                user["last_password_change"] = None
                changed = True
            if "auth_provider" not in user:
                user["auth_provider"] = "local"
                changed = True
            email = str(user.get("email", "")).strip()
            if email and not is_deliverable_alert_email(email):
                user["email"] = ""
                changed = True
            if username == "admin" and user.get("password"):
                try:
                    stored_pwd = bytes.fromhex(user["password"])
                    if SecurityUtils.verify_password(stored_pwd, "admin"):
                        user["password_change_required"] = True
                        changed = True
                        logger.warning("Detected weak legacy admin password; forced password change is enabled.")
                except Exception:
                    pass
        if changed:
            self.save_users()

    def _get_lockout_remaining_seconds(self, user: dict[str, Any]) -> int:
        lockout_until = user.get("lockout_until")
        if not lockout_until:
            return 0
        try:
            unlock_at = datetime.datetime.fromisoformat(lockout_until)
            remaining = (unlock_at - datetime.datetime.utcnow()).total_seconds()
            if remaining <= 0:
                user["lockout_until"] = None
                user["failed_attempts"] = 0
                self.save_users()
                return 0
            return int(remaining)
        except Exception:
            user["lockout_until"] = None
            user["failed_attempts"] = 0
            self.save_users()
            return 0

    def load_users(self) -> None:
        self.user_db_file.parent.mkdir(parents=True, exist_ok=True)
        if self.user_db_file.exists():
            try:
                decrypted = SecurityUtils.decrypt_data(self.user_db_file.read_bytes(), self.encryption_key)
                self.users = json.loads(decrypted.decode("utf-8") if isinstance(decrypted, bytes) else decrypted)
                if not isinstance(self.users, dict):
                    raise ValueError("User database format is invalid")
            except Exception as exc:
                logger.error("Failed to load users: %s", exc)
                self._create_bootstrap_admin(reason="recovery from user database load failure")
                return
            try:
                self._ensure_user_defaults()
            except Exception as exc:
                logger.error("Failed to normalize user defaults (users kept): %s", exc)
            return
        self._create_bootstrap_admin(reason="first run")

    def save_users(self) -> None:
        try:
            payload = json.dumps(self.users).encode("utf-8")
            encrypted = SecurityUtils.encrypt_data(payload, self.encryption_key)
            self.user_db_file.parent.mkdir(parents=True, exist_ok=True)
            self.user_db_file.write_bytes(encrypted)
            logger.info("User database saved successfully")
        except Exception as exc:
            logger.error("Failed to save users: %s", exc)

    def add_user(self, username: str, password: str, role: str, email: str) -> bool:
        if username in self.users or role not in self.ROLES:
            return False
        meets_policy, _ = self._password_meets_policy(password)
        if not meets_policy:
            return False
        self.users[username] = {
            "password": SecurityUtils.hash_password(password).hex(),
            "role": role,
            "email": email,
            "auth_provider": "local",
            "password_change_required": False,
            "failed_attempts": 0,
            "lockout_until": None,
            "last_password_change": datetime.datetime.utcnow().isoformat(),
        }
        self.save_users()
        SecurityUtils.secure_log("USER_ADDED", f"New user {username} with role {role} added")
        _audit(
            self.audit_log_file,
            actor="system",
            action="user_create",
            resource=f"user/{username}",
            outcome="success",
            details={"role": role, "email": email},
            auth_provider="local",
        )
        return True

    def _authenticate_local(self, username: str, password: str):
        if username not in self.users:
            SecurityUtils.secure_log("LOGIN_FAILED", f"Failed login attempt for username: {username}", "warning")
            return False, None, "Invalid username or password.", False, {"auth_provider": "local"}
        user = self.users[username]
        remaining_lockout = self._get_lockout_remaining_seconds(user)
        if remaining_lockout > 0:
            minutes_left = max(1, int(math.ceil(remaining_lockout / 60)))
            return False, None, f"Account locked. Try again in {minutes_left} minute(s).", False, {"auth_provider": "local"}
        try:
            stored_pwd_hex = user.get("password")
            if not stored_pwd_hex:
                return False, None, "This account does not support local password login.", False, {"auth_provider": "local"}
            stored_pwd = bytes.fromhex(stored_pwd_hex)
            if SecurityUtils.verify_password(stored_pwd, password):
                user["failed_attempts"] = 0
                user["lockout_until"] = None
                user["last_login"] = datetime.datetime.utcnow().isoformat()
                user["auth_provider"] = "local"
                self.save_users()
                require_change = bool(user.get("password_change_required", False))
                SecurityUtils.secure_log("LOGIN", f"User {username} logged in successfully")
                return True, user["role"], "Login successful.", require_change, {"auth_provider": "local"}
        except Exception as exc:
            logger.error("Authentication error for %s: %s", username, exc)
        attempts = int(user.get("failed_attempts", 0)) + 1
        user["failed_attempts"] = attempts
        message = "Invalid username or password."
        if attempts >= self.MAX_FAILED_ATTEMPTS:
            unlock_time = datetime.datetime.utcnow() + datetime.timedelta(minutes=self.LOCKOUT_MINUTES)
            user["lockout_until"] = unlock_time.isoformat()
            user["failed_attempts"] = 0
            message = f"Too many failed attempts. Account locked for {self.LOCKOUT_MINUTES} minutes."
        self.save_users()
        SecurityUtils.secure_log("LOGIN_FAILED", f"Failed login attempt for username: {username}", "warning")
        return False, None, message, False, {"auth_provider": "local"}

    def authenticate(self, username: str, password: str) -> tuple[bool, str | None, str, bool]:
        """4-tuple used by the compact login dialog."""
        ok, role, message, change_required, _ctx = self._authenticate_local(username, password)
        return ok, role, message, change_required

    def ensure_identity_record(self, username: str, role: str, email: str = "", auth_provider: str = "local") -> None:
        username = str(username).strip()
        if not username:
            return
        user = self.users.get(username, {})
        user["role"] = role if role in self.ROLES else "viewer"
        user["email"] = email or user.get("email", "")
        user["auth_provider"] = auth_provider
        user.setdefault("password_change_required", False)
        user.setdefault("failed_attempts", 0)
        user.setdefault("lockout_until", None)
        user.setdefault("last_password_change", None)
        user["last_login"] = datetime.datetime.utcnow().isoformat()
        self.users[username] = user
        self.save_users()

    def _resolve_auth_provider(self):
        provider_name = str((self.auth_config or {}).get("provider", "local")).strip().lower()
        provider = self.auth_providers.get(provider_name)
        if provider is None:
            provider = self.auth_providers.get("local")
            provider_name = "local"
        return provider_name, provider

    def authenticate_user(self, username: str, password: str):
        """5-tuple used by the desktop login dialog (provider + auth_context)."""
        try:
            from app.monitoring.observability import OBSERVABILITY
        except Exception:
            OBSERVABILITY = None
        auth_span = OBSERVABILITY.start_span("auth.login", {"username": username}) if OBSERVABILITY else None
        if OBSERVABILITY:
            OBSERVABILITY.inc_counter("auth_attempts_total", labels={"result": "attempt"})
        provider_name, provider = self._resolve_auth_provider()
        source_context = get_runtime_source_context()
        try:
            authenticated, role, message, require_password_change, auth_context = provider.authenticate(
                username, password, self
            )
            auth_context = auth_context or {}
            resolved_provider = auth_context.get("auth_provider", provider_name)
            if authenticated:
                _audit(
                    self.audit_log_file,
                    actor=username,
                    action="login",
                    resource="auth/session",
                    outcome="success",
                    details={"role": role, "password_change_required": bool(require_password_change)},
                    auth_provider=resolved_provider,
                    source_context=source_context,
                )
                if OBSERVABILITY:
                    OBSERVABILITY.inc_counter("auth_attempts_total", labels={"result": "success"})
                    OBSERVABILITY.end_span(auth_span, status="ok", attributes={"auth_provider": resolved_provider})
                return True, role, message, require_password_change, auth_context
            _audit(
                self.audit_log_file,
                actor=username,
                action="login",
                resource="auth/session",
                outcome="failed",
                details={"message": message},
                auth_provider=resolved_provider,
                source_context=source_context,
            )
            if OBSERVABILITY:
                OBSERVABILITY.inc_counter("auth_attempts_total", labels={"result": "failed"})
                OBSERVABILITY.end_span(auth_span, status="error", attributes={"auth_provider": resolved_provider})
            return False, None, message, False, auth_context
        except Exception as exc:
            _audit(
                self.audit_log_file,
                actor=username,
                action="login",
                resource="auth/session",
                outcome="error",
                details={"error": str(exc)},
                auth_provider=provider_name,
                source_context=source_context,
            )
            if OBSERVABILITY:
                OBSERVABILITY.inc_counter("auth_attempts_total", labels={"result": "error"})
                OBSERVABILITY.end_span(auth_span, status="error", error=exc, attributes={"auth_provider": provider_name})
            return False, None, "Authentication provider error.", False, {"auth_provider": provider_name}

    def update_password(self, username: str, new_password: str) -> tuple[bool, str]:
        if username not in self.users:
            return False, "User not found."
        meets_policy, policy_message = self._password_meets_policy(new_password)
        if not meets_policy:
            return False, policy_message
        self.users[username]["password"] = SecurityUtils.hash_password(new_password).hex()
        self.users[username]["password_change_required"] = False
        self.users[username]["failed_attempts"] = 0
        self.users[username]["lockout_until"] = None
        self.users[username]["last_password_change"] = datetime.datetime.utcnow().isoformat()
        self.save_users()
        SecurityUtils.secure_log("PASSWORD_CHANGED", f"User {username} changed password")
        _audit(
            self.audit_log_file,
            actor=username,
            action="password_change",
            resource=f"user/{username}",
            outcome="success",
            details={},
            auth_provider=self.users[username].get("auth_provider", "local"),
        )
        return True, "Password updated successfully."

    def check_permission(self, username: str, permission: str, resource: str = "*") -> bool:
        if username not in self.users:
            _audit(
                self.audit_log_file,
                actor=username,
                action="authorize",
                resource=resource,
                outcome="denied",
                details={"permission": permission, "reason": "unknown_user"},
                auth_provider="unknown",
            )
            return False
        user_role = self.users[username]["role"]
        if user_role not in self.ROLES:
            _audit(
                self.audit_log_file,
                actor=username,
                action="authorize",
                resource=resource,
                outcome="denied",
                details={"permission": permission, "reason": "invalid_role", "role": user_role},
                auth_provider=self.users[username].get("auth_provider", "local"),
            )
            return False
        resource = str(resource or "*")
        permission = str(permission)
        rules = self.PERMISSION_MATRIX.get(permission)
        allowed = False
        if rules:
            for selector, roles in rules.items():
                selector = str(selector)
                if selector == "*" and user_role in roles:
                    allowed = True
                elif selector.endswith("*") and resource.startswith(selector[:-1]) and user_role in roles:
                    allowed = True
                elif selector == resource and user_role in roles:
                    allowed = True
                if allowed:
                    break
        else:
            allowed = permission in self.ROLES[user_role]
        if not allowed:
            _audit(
                self.audit_log_file,
                actor=username,
                action="authorize",
                resource=resource,
                outcome="denied",
                details={"permission": permission, "role": user_role},
                auth_provider=self.users[username].get("auth_provider", "local"),
            )
        return allowed
