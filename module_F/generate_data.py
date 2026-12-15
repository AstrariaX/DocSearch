"""为性能实验生成可复现的关系数据。基向量仅用于满足表约束。"""

import os
from hashlib import sha256
from random import Random

from psycopg import Connection

from backend.db.connection import require_test, vector_param
from contracts import DIM


def generate_data(conn: Connection, count: int, seed: int = 42) -> int:
    """新增 count 篇文档及其关联记录，事务由调用方管理。"""
    require_test(conn)
    if os.getenv("DOCSEARCH_TEST") != "1":
        raise RuntimeError("造数要求 DOCSEARCH_TEST=1")
    if type(count) is not int or count < 0 or type(seed) is not int:
        raise ValueError("count 须为非负整数，seed 须为整数")
    if count == 0:
        return 0

    # 均匀分到最多 100 类，打乱物理顺序，避免同类数据集中在相邻的页。
    groups = min(count, 100)
    assignments = [i % groups for i in range(count)]
    Random(seed).shuffle(assignments)
    prefix = "F-" + sha256(str(seed).encode()).hexdigest()[:16] + "-"
    basis = vector_param([1.0] + [0.0] * (DIM - 1))
    with conn.cursor() as cur:
        # 在同一库追加时避开已有文件的内容哈希，空库复跑不依赖自增主键。
        batch = 1
        while cur.execute(
            "SELECT EXISTS (SELECT FROM documents WHERE starts_with(filename, %s))",
            (f"{prefix}{batch}-",),
        ).fetchone()[0]:
            batch += 1
        cur.execute("""
            INSERT INTO categories (name)
            SELECT 'F分类-' || i FROM generate_series(0, %s) AS i
            ON CONFLICT (name) DO NOTHING
        """, (groups - 1,))
        cur.execute("""
            INSERT INTO tags (name) VALUES ('F性能实验') ON CONFLICT (name) DO NOTHING
        """)
        cur.execute("""
            WITH added AS (
                INSERT INTO documents (filename, title, category_id, file_bytes)
                SELECT title || '.txt', title, c.id, convert_to(title, 'UTF8')
                FROM unnest(%s::int[]) WITH ORDINALITY AS a(grp, n)
                JOIN categories c ON c.name = 'F分类-' || a.grp
                CROSS JOIN LATERAL (SELECT %s::text || a.n AS title) AS source
                ORDER BY a.n
                RETURNING id, title, category_id
            ), tagged AS (
                INSERT INTO document_tags (document_id, tag_id)
                SELECT a.id, t.id FROM added a CROSS JOIN tags t WHERE t.name = 'F性能实验'
            ), chunked AS (
                INSERT INTO document_chunks (document_id, chunk_index, content, embedding)
                SELECT id, 0, title, %s::vector FROM added
            ), logged AS (
                INSERT INTO search_history (query, mode, category_id, result_count)
                SELECT title, 'keyword', category_id, 1 FROM added
            )
            SELECT count(*) FROM added
        """, (assignments, f"{prefix}{batch}-", basis))
        return cur.fetchone()[0]
