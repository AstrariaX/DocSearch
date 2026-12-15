"""仅供测试，固定基向量无语义。"""
from psycopg import Connection
from contracts import Chunk, DIM
from backend.db.connection import require_test, vector_param


def embed_query(text: str) -> list[float]:
    if not text.strip():
        raise ValueError("空查询")
    axis = {"索引": 1, "向量": 2}.get(text.strip(), 0)
    return [float(i == axis) for i in range(DIM)]


def prepare_chunks(file_bytes: bytes, filename: str) -> list[Chunk]:
    if not file_bytes or not filename.lower().endswith((".pdf", ".txt")):
        raise ValueError("空文件或扩展名错误")
    page = 1 if filename.lower().endswith(".pdf") else None
    return [Chunk(0, page, "仅测试·模拟片段", embed_query("事务"))]


def insert_chunks(conn: Connection, document_id: int, chunks: list[Chunk]) -> int:
    require_test(conn)
    if not chunks:
        raise ValueError("空分块")
    for c in chunks:
        conn.execute("""INSERT INTO document_chunks
            (document_id,chunk_index,page_no,content,embedding) VALUES (%s,%s,%s,%s,%s::vector)""",
            (document_id, c.chunk_index, c.page_no, c.content, vector_param(c.embedding)))
    return len(chunks)
