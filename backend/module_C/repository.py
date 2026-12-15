"""事务和连接由调用者持有。"""
from psycopg import Connection

from backend.db.connection import vector_param
from contracts import Chunk


def insert_chunks(conn: Connection, document_id: int, chunks: list[Chunk]) -> int:
    if type(document_id) is not int or document_id <= 0 or not chunks:
        raise ValueError("需要有效文档编号和非空分块")
    for index, chunk in enumerate(chunks):
        if chunk.chunk_index != index or not chunk.content.strip() or "\x00" in chunk.content:
            raise ValueError("分块序号或正文无效")
        if chunk.page_no is not None and chunk.page_no < 1:
            raise ValueError("无效页码")

    rows = ((document_id, c.chunk_index, c.page_no, c.content, vector_param(c.embedding))
            for c in chunks)
    with conn.cursor() as cursor:
        cursor.executemany(
            """INSERT INTO document_chunks
               (document_id, chunk_index, page_no, content, embedding)
               VALUES (%s, %s, %s, %s, %s::vector)""",
            rows,
        )
        return cursor.rowcount
