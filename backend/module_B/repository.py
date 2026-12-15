"""A 提供一条真实只读查询示范。B 继续补齐同事务 CRUD。"""
from psycopg import Connection
from contracts import Label, PendingModule


def list_categories(conn: Connection) -> list[Label]:
    rows = conn.execute("SELECT id, name FROM categories ORDER BY id")
    return [Label(*row) for row in rows]


def insert_document(conn: Connection, file_bytes: bytes, filename: str,
                    title: str, category_id: int | None) -> int:
    raise PendingModule("待 B 写入文档并返回主键")
