import pytest
from fastapi.testclient import TestClient

from app.db import connect
from app.main import create_app
from scripts.ingest import MANIFEST, ingest

SECRET = "test-secret-test-secret-test-secret"


def fake_embed(text, kind):
    """모델 없이 쓰는 결정적 임베딩(글자 빈도)."""
    vec = [0.0] * 64
    for ch in text:
        vec[ord(ch) % 64] += 1.0
    return vec


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test.db"
    with connect(path) as conn:
        ingest(conn, MANIFEST, fake_embed)
    return path


@pytest.fixture
def calls():
    return []


@pytest.fixture
def client(db_path, calls):
    def fake_answer(question, chunks):
        calls.append((question, chunks))
        return "가짜 답변"

    return TestClient(create_app(db_path, SECRET, fake_embed, fake_answer))


@pytest.fixture
def login(client):
    def _login(username):
        res = client.post("/auth/login", json={"username": username, "password": f"{username}-demo-pw"})
        assert res.status_code == 200
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    return _login
