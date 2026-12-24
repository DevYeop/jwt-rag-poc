import time

import jwt
import pytest

from tests.conftest import SECRET


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_wrong_password(client):
    assert client.post("/auth/login", json={"username": "exec", "password": "nope"}).status_code == 401
    assert client.post("/auth/login", json={"username": "ghost", "password": "nope"}).status_code == 401


def test_me(client, login):
    assert client.get("/me", headers=login("lead")).json() == {"username": "lead", "level": 2}


@pytest.mark.parametrize("token", [
    "garbage",
    jwt.encode({"sub": "exec", "exp": time.time() + 60}, "x" * 40, algorithm="HS256"),
    jwt.encode({"sub": "exec", "exp": time.time() - 60}, SECRET, algorithm="HS256"),
    jwt.encode({"sub": "exec"}, SECRET, algorithm="HS256"),
    jwt.encode({"sub": "exec", "exp": time.time() + 60}, None, algorithm="none"),
])
def test_bad_tokens_rejected(client, token):
    assert client.get("/me", headers=bearer(token)).status_code == 401


def test_no_token(client):
    assert client.post("/ask", json={"question": "안녕"}).status_code == 401


def test_level_claim_in_token_is_ignored(client):
    token = jwt.encode({"sub": "staff", "level": 3, "exp": time.time() + 60}, SECRET, algorithm="HS256")
    assert client.get("/me", headers=bearer(token)).json()["level"] == 1
