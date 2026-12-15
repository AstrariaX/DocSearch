from psycopg import Connection
from contracts import Chunk, PendingModule


def insert_chunks(conn: Connection, document_id: int, chunks: list[Chunk]) -> int:
    raise PendingModule("待 C 实现批量写入，禁止提交外部事务")
