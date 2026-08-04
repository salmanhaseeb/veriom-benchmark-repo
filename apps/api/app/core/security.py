"""Password hashing, JWT issuance/verification, and API key hashing.

Kept isolated so that every other layer depends on this module rather than
reimplementing crypto primitives.
"""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any

import jwt
from passlib.context import CryptContext

from app.core.config import get_settings

settings = get_settings()

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class TokenType(str, Enum):
    ACCESS = "access"
    REFRESH = "refresh"
    PASSWORD_RESET = "password_reset"


def hash_password(plain_password: str) -> str:
    return _pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return _pwd_context.verify(plain_password, password_hash)


def _create_token(
    subject: str, token_type: TokenType, expires_delta: timedelta, extra_claims: dict[str, Any] | None = None
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type.value,
        "iat": now,
        "exp": now + expires_delta,
        "jti": secrets.token_urlsafe(16),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: str) -> str:
    return _create_token(
        subject=user_id,
        token_type=TokenType.ACCESS,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(user_id: str) -> str:
    return _create_token(
        subject=user_id,
        token_type=TokenType.REFRESH,
        expires_delta=timedelta(minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES),
    )


def create_password_reset_token(user_id: str) -> str:
    return _create_token(
        subject=user_id,
        token_type=TokenType.PASSWORD_RESET,
        expires_delta=timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES),
    )


class InvalidTokenError(Exception):
    pass


def decode_token(token: str, expected_type: TokenType) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise InvalidTokenError("Token is invalid or expired") from exc

    if payload.get("type") != expected_type.value:
        raise InvalidTokenError("Unexpected token type")

    return payload


def generate_api_key() -> tuple[str, str]:
    """Return (plain_key, key_prefix). The plain key is shown once and never stored."""
    raw = secrets.token_urlsafe(32)
    plain_key = f"{settings.API_KEY_PREFIX}_{raw}"
    key_prefix = plain_key[: len(settings.API_KEY_PREFIX) + 9]
    return plain_key, key_prefix


def hash_api_key(plain_key: str) -> str:
    """API keys are hashed with SHA-256 + HMAC secret, not bcrypt, since they are
    high-entropy random tokens (not low-entropy user passwords) and must be
    looked up by exact match rather than verified one at a time."""
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), plain_key.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_api_key(plain_key: str, key_hash: str) -> bool:
    return hmac.compare_digest(hash_api_key(plain_key), key_hash)
