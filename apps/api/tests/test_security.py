import pytest

from app.core.security import (
    InvalidTokenError,
    TokenType,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_api_key,
    hash_api_key,
    hash_password,
    verify_api_key,
    verify_password,
)


def test_hash_password_does_not_return_plaintext() -> None:
    hashed = hash_password("correct-horse-battery-9")
    assert hashed != "correct-horse-battery-9"
    assert verify_password("correct-horse-battery-9", hashed)
    assert not verify_password("wrong-password", hashed)


def test_access_token_round_trips() -> None:
    token = create_access_token("user-123")
    payload = decode_token(token, TokenType.ACCESS)
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"


def test_access_token_rejected_as_refresh_token() -> None:
    token = create_access_token("user-123")
    with pytest.raises(InvalidTokenError):
        decode_token(token, TokenType.REFRESH)


def test_refresh_token_rejected_as_access_token() -> None:
    token = create_refresh_token("user-123")
    with pytest.raises(InvalidTokenError):
        decode_token(token, TokenType.ACCESS)


def test_garbage_token_is_invalid() -> None:
    with pytest.raises(InvalidTokenError):
        decode_token("not-a-jwt", TokenType.ACCESS)


def test_generated_api_key_is_high_entropy_and_prefixed() -> None:
    plain_key, prefix = generate_api_key()
    assert plain_key.startswith("vbs_")
    assert plain_key.startswith(prefix)
    other_key, _ = generate_api_key()
    assert plain_key != other_key


def test_api_key_hash_is_deterministic_and_verifiable() -> None:
    plain_key, _ = generate_api_key()
    key_hash = hash_api_key(plain_key)
    assert key_hash != plain_key
    assert verify_api_key(plain_key, key_hash)
    assert not verify_api_key("vbs_wrong-key", key_hash)
