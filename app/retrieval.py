from sqlite_vec import serialize_float32


def search(conn, query_vec, user_level, k=4):
    """권한 필터는 이 SQL 한 곳에만 있다. 허용된 청크만 거리순으로 돌려준다."""
    rows = conn.execute(
        """
        SELECT doc, level, text FROM chunks
        WHERE level <= ?
        ORDER BY vec_distance_cosine(embedding, ?)
        LIMIT ?
        """,
        (user_level, serialize_float32(query_vec), k),
    ).fetchall()
    return [{"doc": d, "level": lv, "text": t} for d, lv, t in rows]
