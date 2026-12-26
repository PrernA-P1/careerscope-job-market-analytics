"""Password hashing, validation, and session token helpers."""
from datetime import datetime, timezone
import hashlib
import re
import secrets
import bcrypt

BCRYPT_ROUNDS = 12
USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9._-]{3,32}$')


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def normalize_username(username: str) -> str:
    return (username or '').strip().lower()


def validate_username(username: str) -> tuple[bool, str]:
    cleaned = (username or '').strip()
    if not cleaned:
        return False, 'Username is required.'
    if not USERNAME_PATTERN.match(cleaned):
        return False, 'Username must be 3–32 characters (letters, numbers, dot, underscore, or hyphen).'
    return True, ''


def validate_password_strength(password: str, min_length: int = 8) -> tuple[bool, str]:
    if not password or not password.strip():
        return False, 'Password is required.'
    if len(password) < min_length:
        return False, f'Password must be at least {min_length} characters long.'
    if not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
        return False, 'Password must contain at least one letter and one number.'
    return True, ''


def hash_password(plain_password: str) -> str:
    if not isinstance(plain_password, str) or not plain_password:
        raise ValueError('Password must be a non-empty string.')
    hashed = bcrypt.hashpw(plain_password.encode('utf-8'), bcrypt.gensalt(rounds=BCRYPT_ROUNDS))
    return hashed.decode('utf-8')


def verify_password(plain_password: str, password_hash: str) -> bool:
    if not plain_password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), password_hash.encode('utf-8'))
    except (ValueError, TypeError):
        return False


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256((token or '').encode('utf-8')).hexdigest()
