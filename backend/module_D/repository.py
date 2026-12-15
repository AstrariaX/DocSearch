from psycopg import Connection
from contracts import Hit, PendingModule


def keyword(conn: Connection, query: str, category_id: int | None, limit: int) -> list[Hit]:
    raise PendingModule("待 D 实现关键字查询")


def semantic(conn: Connection, vector: list[float], category_id: int | None, limit: int) -> list[Hit]:
    raise PendingModule("待 D 实现余弦距离查询")
