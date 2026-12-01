import pytest

from app.core.security import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("secret123")
    assert h != "secret123"
    assert verify_password("secret123", h) is True
    assert verify_password("wrong", h) is False


def test_access_token_roundtrip():
    token = create_access_token("user-id-1")
    payload = decode_token(token)
    assert payload["sub"] == "user-id-1"
    assert payload["type"] == "access"


def test_decode_invalid_token_raises():
    with pytest.raises(Exception):
        decode_token("not-a-token")
