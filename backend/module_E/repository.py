from psycopg import Connection
from contracts import Dashboard, PendingModule
from .schemas import HistoryItem


def history(conn: Connection) -> list[HistoryItem]:
    raise PendingModule("待 E 按时间与 id 倒序查询")


def statistics(conn: Connection) -> Dashboard:
    raise PendingModule("待 E 实现聚合查询")
