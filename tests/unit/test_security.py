import importlib.util
from pathlib import Path

import jwt
import pytest

path = Path(__file__).parents[2] / "services/auth-service/app/security.py"
spec = importlib.util.spec_from_file_location("security", path)
security = importlib.util.module_from_spec(spec)
spec.loader.exec_module(security)


def test_password_round_trip():
    stored = security.hash_password("correct horse")
    assert security.verify_password("correct horse", stored)
    assert not security.verify_password("wrong", stored)


def test_token_with_other_secret_is_rejected(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "a" * 40)
    token = security.issue_token(7, "a@b.kz")
    assert security.decode_token(token)["sub"] == "7"
    monkeypatch.setenv("JWT_SECRET", "b" * 40)
    with pytest.raises(jwt.InvalidSignatureError):
        security.decode_token(token)
