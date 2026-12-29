"""Password hashes (CFG-43). Stores no password and reads no file."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os

# The parameters of scrypt that OWASP gives as a minimum for an interactive login.
_N, _R, _P = 2**15, 8, 1
_MEMORY_LIMIT = 64 * 1024 * 1024
_SALT_BYTES = 16


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, maxmem=_MEMORY_LIMIT)


def hash_password(password: str) -> str:
    salt = os.urandom(_SALT_BYTES)
    parts = (base64.b64encode(salt), base64.b64encode(_derive(password, salt)))
    return "scrypt$" + "$".join(part.decode() for part in parts)


def verify_password(password: str, stored: str) -> bool:
    try:
        kind, salt, expected = stored.split("$")
        if kind != "scrypt":
            return False
        return hmac.compare_digest(
            _derive(password, base64.b64decode(salt)), base64.b64decode(expected)
        )
    except ValueError:
        return False
