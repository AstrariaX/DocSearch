"""D 模块仓储层：仅负责参数化 SQL 查询与 Hit 实体组装。"""
from psycopg import Connection
from backend.db.connection import vector_param
from contracts import Hit

_KEYWORD_SQL_ALL = """
SELECT k.document_id, d.filename, d.title, k.chunk_index, k.page_no, k.content
FROM document_chunks k
JOIN documents d ON d.id = k.document_id
WHERE strpos(lower(k.content), lower(%s)) > 0
ORDER BY strpos(lower(k.content), lower(%s)) ASC, k.id ASC
LIMIT %s
"""

_KEYWORD_SQL_BY_CATEGORY = """
SELECT k.document_id, d.filename, d.title, k.chunk_index, k.page_no, k.content
FROM document_chunks k
JOIN documents d ON d.id = k.document_id
WHERE d.category_id = %s
  AND strpos(lower(k.content), lower(%s)) > 0
ORDER BY strpos(lower(k.content), lower(%s)) ASC, k.id ASC
LIMIT %s
"""

_SEMANTIC_SQL_ALL = """
SELECT k.document_id, d.filename, d.title, k.chunk_index, k.page_no, k.content,
       1 - (k.embedding <=> %s::vector) AS similarity
FROM document_chunks k
JOIN documents d ON d.id = k.document_id
ORDER BY k.embedding <=> %s::vector ASC, k.id ASC
LIMIT %s
"""

_SEMANTIC_SQL_BY_CATEGORY = """
SELECT k.document_id, d.filename, d.title, k.chunk_index, k.page_no, k.content,
       1 - (k.embedding <=> %s::vector) AS similarity
FROM document_chunks k
JOIN documents d ON d.id = k.document_id
WHERE d.category_id = %s
ORDER BY k.embedding <=> %s::vector ASC, k.id ASC
LIMIT %s
"""


def category_exists(conn: Connection, category_id: int) -> bool:
    """检查分类主键是否存在，供服务层决定历史记录的 category_id。"""
    row = conn.execute("SELECT 1 FROM categories WHERE id = %s", (category_id,)).fetchone()
    return row is not None


def keyword(conn: Connection, query: str, category_id: int | None, limit: int) -> list[Hit]:
    """按字面不区分大小写子串匹配分块，按首次出现位置升序、分块 id 升序。"""
    if category_id is None:
        rows = conn.execute(_KEYWORD_SQL_ALL, (query, query, limit)).fetchall()
    else:
        rows = conn.execute(_KEYWORD_SQL_BY_CATEGORY, (category_id, query, query, limit)).fetchall()
    return [
        Hit(
            document_id=int(doc_id),
            filename=filename,
            title=title,
            chunk_index=int(chunk_index),
            page_no=None if page_no is None else int(page_no),
            content=content,
            similarity=None,
        )
        for doc_id, filename, title, chunk_index, page_no, content in rows
    ]


def semantic(conn: Connection, vector: list[float], category_id: int | None, limit: int) -> list[Hit]:
    """按余弦距离升序、分块 id 升序检索分块，返回 similarity = 1 - distance。"""
    vec = vector_param(vector)
    if category_id is None:
        rows = conn.execute(_SEMANTIC_SQL_ALL, (vec, vec, limit)).fetchall()
    else:
        rows = conn.execute(_SEMANTIC_SQL_BY_CATEGORY, (vec, category_id, vec, limit)).fetchall()
    return [
        Hit(
            document_id=int(doc_id),
            filename=filename,
            title=title,
            chunk_index=int(chunk_index),
            page_no=None if page_no is None else int(page_no),
            content=content,
            similarity=float(similarity),
        )
        for doc_id, filename, title, chunk_index, page_no, content, similarity in rows
    ]

