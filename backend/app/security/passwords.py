"""Password hashing: Argon2id (argon2-cffi). A stdlib scrypt fallback exists ONLY so the
module imports where argon2-cffi is not installed; production requires argon2-cffi
(see requirements.txt) and the hash prefix tells verify() which scheme was used."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os

try:  # pragma: no cover - depends on environment
    from argon2 import PasswordHasher
    from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
    _ph: "PasswordHasher | None" = PasswordHasher()
except ImportError:  # pragma: no cover
    _ph = None

_SCRYPT_N, _SCRYPT_R, _SCRYPT_P = 2**14, 8, 1


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=32)


def hash_password(password: str) -> str:
    if _ph is not None:
        return _ph.hash(password)
    salt = os.urandom(16)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(_scrypt(password, salt)).decode()


def verify_password(password: str, stored: str) -> bool:
    if stored.startswith("scrypt$"):
        try:
            _, salt_b64, digest_b64 = stored.split("$")
            expected = base64.b64decode(digest_b64)
            return hmac.compare_digest(_scrypt(password, base64.b64decode(salt_b64)), expected)
        except ValueError:
            return False
    if _ph is None:
        return False
    try:
        return _ph.verify(stored, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


# Constant-ish time login for unknown emails (avoid user enumeration by timing).
DUMMY_HASH = hash_password("not-a-real-password")
