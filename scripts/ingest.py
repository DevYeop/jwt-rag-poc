"""data/manifest.json에 적힌 문서를 청크로 나눠 저장하고 데모 계정을 만든다."""
import json
from pathlib import Path

from sqlite_vec import serialize_float32

from app import embeddings
from app.auth import hash_password
from app.db import connect

MANIFEST = Path(__file__).resolve().parent.parent / "data" / "manifest.json"
# 로컬 PoC 전용 데모 계정. 실제 서비스에 쓰지 않는다.
DEMO_USERS = {"staff": 1, "lead": 2, "exec": 3}


def ingest(conn, manifest_path, embed):
    manifest_path = Path(manifest_path)
    folder = manifest_path.parent
    entries = json.loads(manifest_path.read_text(encoding="utf-8"))

    for e in entries:
        if e.get("level") not in (1, 2, 3):
            raise ValueError(f"{e.get('file')}: level은 1, 2, 3 중 하나여야 합니다.")
    unlisted = {p.name for p in folder.glob("*.md")} - {e["file"] for e in entries}
    if unlisted:
        raise ValueError(f"등급이 지정되지 않은 문서: {sorted(unlisted)}")

    conn.execute("DELETE FROM chunks")
    for e in entries:
        content = (folder / e["file"]).read_text(encoding="utf-8")
        for chunk in (p.strip() for p in content.split("\n\n")):
            if not chunk or chunk.startswith("#"):
                continue
            vec = serialize_float32(embed(chunk, "passage"))
            conn.execute(
                "INSERT INTO chunks (doc, level, text, embedding) VALUES (?, ?, ?, ?)",
                (e["file"], e["level"], chunk, vec),
            )
    for name, level in DEMO_USERS.items():
        conn.execute(
            "INSERT OR REPLACE INTO users VALUES (?, ?, ?)",
            (name, hash_password(f"{name}-demo-pw"), level),
        )


if __name__ == "__main__":
    from app.main import DEFAULT_DB

    with connect(DEFAULT_DB) as conn:
        ingest(conn, MANIFEST, embeddings.embed)
        total = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    print(f"청크 {total}개 저장: {DEFAULT_DB.name}")
