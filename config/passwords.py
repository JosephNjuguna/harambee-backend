"""Password hashing, compatible with the hashes already stored in Firestore.

Django stored passwords as  pbkdf2_sha256$<iterations>$<salt>$<base64 hash>.
This module reads and writes exactly that format with only the standard library,
so existing users can still log in and the backend no longer needs Django.
"""
import base64
import hashlib
import hmac
import secrets
import string

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 1_000_000
_SALT_CHARS = string.ascii_letters + string.digits


def _encode(password, salt, iterations):
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
    )
    return f"{ALGORITHM}${iterations}${salt}${base64.b64encode(digest).decode('ascii').strip()}"


def make_password(password):
    salt = "".join(secrets.choice(_SALT_CHARS) for _ in range(22))
    return _encode(password, salt, ITERATIONS)


def check_password(password, encoded):
    try:
        algorithm, iterations, salt, _ = encoded.split("$", 3)
        iterations = int(iterations)
    except (AttributeError, ValueError):
        return False
    if algorithm != ALGORITHM or iterations <= 0:
        return False
    return hmac.compare_digest(
        _encode(password, salt, iterations).encode("utf-8"), encoded.encode("utf-8")
    )
