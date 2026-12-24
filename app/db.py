import sqlite3
from contextlib import contextmanager

import sqlite_vec

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password_hash BLOB NOT NULL,
    level INTEGER NOT NULL CHECK (level BETWEEN 1 AND 3)
);
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY,
    doc TEXT NOT NULL,
    level INTEGER NOT NULL CHECK (level BETWEEN 1 AND 3),
    text TEXT NOT NULL,
    embedding BLOB NOT NULL
);
"""


@contextmanager
def connect(path):
    """sqlite-vec를 올린 연결. 정상 종료하면 커밋하고 항상 닫는다."""
    conn = sqlite3.connect(path)
    try:
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
        conn.executescript(SCHEMA)
        with conn:
            yield conn
    finally:
        conn.close()
