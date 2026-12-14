"""
Passwords and session tokens.

Passwords
---------
We never store a password. We store a PBKDF2-SHA256 hash with a random salt:

    pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>

PBKDF2 is in the Python standard library, so the app needs no extra package.
A stolen database file does not give the passwords back.

Session tokens
--------------
A token looks like:  <user_id>.<expiry_timestamp>.<signature>
The signature is an HMAC-SHA256 of "user_id.expiry" with the server secret.
The server can check a token without a database lookup, and nobody can forge
one without the secret.
"""

import hashlib
import hmac
import secrets
import time

from backend.config import SECRET_KEY, SESSION_DAYS

ITERATIONS = 260_000


def hash_password(password: str) -> str:
    """Turn a password into a salted hash we can store."""
    if not password:
        raise ValueError("password must not be empty")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Check a typed password against the stored hash.

    `hmac.compare_digest` compares in constant time, so an attacker cannot
    learn the hash byte by byte from the response time.
    """
    try:
        algorithm, iterations, salt, expected = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, AttributeError):
        return False


def _sign(payload: str) -> str:
    return hmac.new(SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def create_token(user_id: int) -> str:
    """Make a signed token that expires after the session period."""
    expiry = int(time.time()) + SESSION_DAYS * 24 * 60 * 60
    payload = f"{user_id}.{expiry}"
    return f"{payload}.{_sign(payload)}"


def read_token(token: str) -> int | None:
    """Return the user id from a valid token, or None when it is not valid."""
    if not token:
        return None
    parts = token.split(".")
    if len(parts) != 3:
        return None
    user_id_text, expiry_text, signature = parts
    payload = f"{user_id_text}.{expiry_text}"
    if not hmac.compare_digest(signature, _sign(payload)):
        return None
    try:
        if int(expiry_text) < int(time.time()):
            return None
        return int(user_id_text)
    except ValueError:
        return None
