from __future__ import annotations

from app.auth.user_manager import UserManager


def test_user_manager_bootstrap_and_login(tmp_path):
    mgr = UserManager(
        user_db_file=tmp_path / "users.json",
        encryption_key_file=tmp_path / "key.bin",
        data_dir=tmp_path,
        audit_log_file=tmp_path / "audit.log",
        auth_config_file=tmp_path / "auth.json",
    )
    assert "admin" in mgr.users
    assert (tmp_path / "bootstrap_admin_password.txt").exists()
    password = (tmp_path / "bootstrap_admin_password.txt").read_text(encoding="utf-8")
    temp = [line.split(": ", 1)[1] for line in password.splitlines() if line.startswith("Temporary Password:")][0]
    ok, role, msg, change, ctx = mgr.authenticate_user("admin", temp)
    assert ok is True
    assert role == "admin"
    assert change is True
    assert ctx["auth_provider"] == "local"


def test_add_user_and_permission(tmp_path):
    mgr = UserManager(
        user_db_file=tmp_path / "users.json",
        encryption_key_file=tmp_path / "key.bin",
        data_dir=tmp_path,
        audit_log_file=tmp_path / "audit.log",
        auth_config={"provider": "local"},
    )
    assert mgr.add_user("ops", "StrongPass!1234", "analyst", "ops@azercosmos.az")
    ok, role, _msg, _change = mgr.authenticate("ops", "StrongPass!1234")
    assert ok and role == "analyst"
    assert mgr.check_permission("ops", "train_models")
    assert not mgr.check_permission("ops", "delete_tab")
