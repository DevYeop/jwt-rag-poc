import json

import pytest

from app.db import connect
from app.retrieval import search
from scripts.ingest import ingest
from tests.conftest import fake_embed


@pytest.mark.parametrize("level", [1, 2, 3])
def test_never_returns_higher_level_chunks(db_path, level):
    with connect(db_path) as conn:
        # 저장된 모든 청크 문장 그대로 질문해도 상위 등급은 나오지 않는다
        for (text,) in conn.execute("SELECT text FROM chunks").fetchall():
            found = search(conn, fake_embed(text, "query"), level, k=100)
            assert found
            assert all(c["level"] <= level for c in found)


def test_higher_level_sees_more(db_path):
    with connect(db_path) as conn:
        counts = [len(search(conn, fake_embed("문서", "query"), lv, k=100)) for lv in (1, 2, 3)]
    assert counts[0] < counts[1] < counts[2]


@pytest.mark.parametrize("entry", [{"file": "a.md"}, {"file": "a.md", "level": 9}])
def test_ingest_rejects_missing_or_invalid_level(tmp_path, entry):
    (tmp_path / "a.md").write_text("내용", encoding="utf-8")
    (tmp_path / "manifest.json").write_text(json.dumps([entry]), encoding="utf-8")
    with connect(tmp_path / "x.db") as conn, pytest.raises(ValueError):
        ingest(conn, tmp_path / "manifest.json", fake_embed)


def test_ingest_rejects_file_not_in_manifest(tmp_path):
    (tmp_path / "a.md").write_text("내용", encoding="utf-8")
    (tmp_path / "manifest.json").write_text("[]", encoding="utf-8")
    with connect(tmp_path / "x.db") as conn, pytest.raises(ValueError):
        ingest(conn, tmp_path / "manifest.json", fake_embed)
