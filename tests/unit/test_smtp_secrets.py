from __future__ import annotations

import json

from app.security.smtp_secrets import (
    public_email_config,
    resolve_email_config,
    resolve_smtp_password,
    save_email_config,
)


def test_public_email_config_blanks_password():
    out = public_email_config({"smtp_username": "ops@x", "smtp_password": "secret"})
    assert out["smtp_password"] == ""
    assert out["smtp_username"] == "ops@x"


def test_resolve_prefers_env_over_file(tmp_path, monkeypatch):
    path = tmp_path / "email_config.json"
    path.write_text(json.dumps({"smtp_username": "ops@x", "smtp_password": "file-pass"}), encoding="utf-8")
    monkeypatch.setenv("MONITOR_SMTP_PASSWORD", "env-pass")
    monkeypatch.delenv("MONITOR_SMTP_USERNAME", raising=False)
    cfg = resolve_email_config(path)
    assert cfg["smtp_password"] == "env-pass"
    assert cfg["password_backend"] == "env"


def test_save_does_not_write_password_when_keyring_works(tmp_path, monkeypatch):
    stored: dict[str, str] = {}

    class _FakeKeyring:
        @staticmethod
        def set_password(service, user, password):
            stored[f"{service}:{user}"] = password

        @staticmethod
        def get_password(service, user):
            return stored.get(f"{service}:{user}")

    monkeypatch.setitem(__import__("sys").modules, "keyring", _FakeKeyring)
    monkeypatch.delenv("MONITOR_SMTP_PASSWORD", raising=False)
    path = tmp_path / "email_config.json"
    save_email_config(
        path,
        {
            "smtp_server": "smtp.example",
            "smtp_username": "ops@x",
            "smtp_password": "secret-app-pw",
            "from_email": "ops@x",
        },
    )
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk["smtp_password"] == ""
    assert stored["SDA-v4-smtp:ops@x"] == "secret-app-pw"


def test_legacy_file_password_still_resolves(tmp_path, monkeypatch):
    path = tmp_path / "email_config.json"
    path.write_text(
        json.dumps({"smtp_username": "ops@x", "smtp_password": "legacy"}),
        encoding="utf-8",
    )
    monkeypatch.delenv("MONITOR_SMTP_PASSWORD", raising=False)
    password, backend = resolve_smtp_password("ops@x", "legacy")
    assert password == "legacy"
    assert backend == "file"
    cfg = resolve_email_config(path)
    assert cfg["smtp_password"] == "legacy"
    assert cfg["password_backend"] == "file"


def test_save_never_writes_plaintext_password_when_keyring_fails(tmp_path, monkeypatch):
    class _BrokenKeyring:
        @staticmethod
        def set_password(service, user, password):
            raise RuntimeError("no keyring")

        @staticmethod
        def get_password(service, user):
            return None

    monkeypatch.setitem(__import__("sys").modules, "keyring", _BrokenKeyring)
    monkeypatch.delenv("MONITOR_SMTP_PASSWORD", raising=False)
    path = tmp_path / "email_config.json"
    path.write_text(
        json.dumps({"smtp_username": "ops@x", "smtp_password": "legacy-plain"}),
        encoding="utf-8",
    )
    save_email_config(
        path,
        {
            "smtp_server": "smtp.example",
            "smtp_username": "ops@x",
            "smtp_password": "should-not-persist",
            "from_email": "ops@x",
        },
    )
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk.get("smtp_password") == ""
    assert on_disk.get("password_backend") == "env_required"
