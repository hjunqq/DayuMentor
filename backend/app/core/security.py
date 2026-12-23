import base64
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from cryptography.fernet import Fernet

from app.core.config import settings

# 去除易混淆字符 0/O/1/I/L
ACCESS_CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def generate_access_code(length: int = 8) -> str:
    return "".join(secrets.choice(ACCESS_CODE_ALPHABET) for _ in range(length))


def hash_access_code(code: str) -> str:
    normalized = code.strip().upper()
    digest = hashlib.sha256(f"{settings.JWT_SECRET_KEY}:{normalized}".encode("utf-8")).hexdigest()
    return digest


def verify_access_code(code: str, expected_hash: str) -> bool:
    return secrets.compare_digest(hash_access_code(code), expected_hash)


def _get_fernet() -> Fernet:
    raw = settings.CREDENTIAL_FERNET_KEY.strip()
    if raw:
        key = raw.encode("utf-8")
    else:
        derived = hashlib.sha256(f"fernet:{settings.JWT_SECRET_KEY}".encode("utf-8")).digest()
        key = base64.urlsafe_b64encode(derived)
    return Fernet(key)


def encrypt_access_code(code: str) -> str:
    return _get_fernet().encrypt(code.strip().upper().encode("utf-8")).decode("utf-8")


def decrypt_access_code(cipher: str | None) -> str:
    if not cipher:
        return ""
    try:
        return _get_fernet().decrypt(cipher.encode("utf-8")).decode("utf-8")
    except Exception:
        return ""


def create_access_token(subject: str, role: str, extra: dict[str, Any] | None = None, expires_hours: int | None = None) -> str:
    now = utcnow()
    if expires_hours is None:
        expires_hours = settings.JWT_EXPIRE_HOURS_ADMIN if role == "admin" else settings.JWT_EXPIRE_HOURS_STUDENT
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=expires_hours)).timestamp()),
        "jti": secrets.token_hex(8),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
