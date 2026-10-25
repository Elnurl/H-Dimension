from __future__ import annotations

from app.auth.security import SecurityUtils


def test_password_roundtrip_and_compare():
    stored = SecurityUtils.hash_password("Tmp!StrongPass9")
    assert SecurityUtils.verify_password(stored, "Tmp!StrongPass9")
    assert not SecurityUtils.verify_password(stored, "wrong")


def test_fernet_encrypt_roundtrip(tmp_path):
    key = SecurityUtils.load_encryption_key(tmp_path / "encryption_key.bin")
    token = SecurityUtils.encrypt_data(b'{"admin": true}', key)
    assert token
    assert SecurityUtils.decrypt_data(token, key) == b'{"admin": true}'


def test_tab_config_legacy_aliases(tmp_path):
    from app.monitoring.tab_config import TabConfigurationManager

    mgr = TabConfigurationManager(tmp_path / "tabs.json")
    assert mgr.add_config("t1", {"title": "test"})
    assert mgr.list_configs() == ["t1"]
    assert mgr.get_config("t1")["title"] == "test"
    assert mgr.remove_config("t1")
    assert mgr.list_configs() == []
