import pytest

from app.db import connect


@pytest.mark.parametrize("user,level", [("staff", 1), ("lead", 2), ("exec", 3)])
def test_llm_and_sources_only_get_allowed_chunks(client, login, calls, db_path, user, level):
    with connect(db_path) as conn:
        forbidden = [r[0] for r in conn.execute("SELECT text FROM chunks WHERE level > ?", (level,))]
    res = client.post("/ask", json={"question": forbidden[0] if forbidden else "매출"}, headers=login(user))
    assert res.status_code == 200
    sources = res.json()["sources"]
    assert sources and all(s["level"] <= level for s in sources)
    sent = [c["text"] for c in calls[-1][1]]
    assert sent == [s["text"] for s in sources]
    assert not set(sent) & set(forbidden)


def test_demotion_applies_to_existing_token(client, login, db_path):
    headers = login("exec")
    with connect(db_path) as conn:
        conn.execute("UPDATE users SET level = 1 WHERE username = 'exec'")
    sources = client.post("/ask", json={"question": "인수 계획"}, headers=headers).json()["sources"]
    assert all(s["level"] == 1 for s in sources)


def test_no_visible_chunks_skips_llm(client, login, calls, db_path):
    headers = login("staff")
    with connect(db_path) as conn:
        conn.execute("DELETE FROM chunks WHERE level = 1")
    body = client.post("/ask", json={"question": "휴가"}, headers=headers).json()
    assert body["sources"] == [] and calls == []
