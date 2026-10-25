from __future__ import annotations

import base64
import hashlib
import logging
import os
import secrets
from pathlib import Path

logger = logging.getLogger("STDMS.Auth.Security")

_FERNET_PREFIX = b"F1:"
_DEFAULT_KEY_FILE = Path("keys/encryption_key.bin")

try:
    from cryptography.fernet import Fernet, InvalidToken

    _FERNET = True
except ImportError:
    Fernet = None  # type: ignore[misc, assignment]
    InvalidToken = Exception  # type: ignore[misc, assignment]
    _FERNET = False


class SecurityUtils:
    @staticmethod
    def hash_password(password: str, salt: bytes | None = None) -> bytes:
        if salt is None:
            salt = os.urandom(32)
        key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
        return salt + key

    @staticmethod
    def verify_password(stored_password: bytes, provided_password: str) -> bool:
        salt = stored_password[:32]
        key = stored_password[32:]
        new_key = hashlib.pbkdf2_hmac("sha256", provided_password.encode("utf-8"), salt, 100_000)
        return secrets.compare_digest(new_key, key)

    @staticmethod
    def load_encryption_key(key_file: Path | str | None = None) -> bytes:
        path = Path(key_file) if key_file is not None else _DEFAULT_KEY_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            return path.read_bytes()
        key = secrets.token_bytes(32)
        path.write_bytes(key)
        return key

    @staticmethod
    def _fernet_from_key(key: bytes):
        if not _FERNET:
            return None
        return Fernet(base64.urlsafe_b64encode(key[:32]))

    @staticmethod
    def encrypt_data(data: bytes | str, key: bytes | None = None) -> bytes:
        if key is None:
            key = SecurityUtils.load_encryption_key()
        if isinstance(data, str):
            data = data.encode("utf-8")
        fernet = SecurityUtils._fernet_from_key(key)
        if fernet is not None:
            return base64.b64encode(_FERNET_PREFIX + fernet.encrypt(data))
        logger.warning("cryptography package unavailable; using legacy XOR encryption")
        return SecurityUtils._encrypt_data_xor(data, key)

    @staticmethod
    def _encrypt_data_xor(data: bytes, key: bytes) -> bytes:
        iv = secrets.token_bytes(16)
        stretched_key = b""
        for i in range(0, len(data), len(key)):
            stretched_key += hashlib.sha256(key + str(i).encode()).digest()
        stretched_key = stretched_key[: len(data)]
        encrypted = bytes(data[i] ^ stretched_key[i] for i in range(len(data)))
        return base64.b64encode(iv + encrypted)

    @staticmethod
    def decrypt_data(encrypted_data: bytes, key: bytes | None = None) -> bytes:
        if key is None:
            key = SecurityUtils.load_encryption_key()
        raw = base64.b64decode(encrypted_data)
        if raw.startswith(_FERNET_PREFIX):
            fernet = SecurityUtils._fernet_from_key(key)
            if fernet is None:
                raise RuntimeError("Fernet payload requires the cryptography package")
            try:
                return fernet.decrypt(raw[len(_FERNET_PREFIX) :])
            except InvalidToken as exc:
                raise RuntimeError("Failed to decrypt Fernet payload") from exc
        return SecurityUtils._decrypt_data_xor(raw, key)

    @staticmethod
    def _decrypt_data_xor(data: bytes, key: bytes) -> bytes:
        payload = data[16:]
        stretched_key = b""
        for i in range(0, len(payload), len(key)):
            stretched_key += hashlib.sha256(key + str(i).encode()).digest()
        stretched_key = stretched_key[: len(payload)]
        return bytes(payload[i] ^ stretched_key[i] for i in range(len(payload)))

    @staticmethod
    def secure_log(action: str, message: str, level: str = "info") -> None:
        log = getattr(logger, level, logger.info)
        log("%s: %s", action, message)
