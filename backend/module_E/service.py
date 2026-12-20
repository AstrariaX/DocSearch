"""E 的服务层保留原 history、statistics 入口，内部直接调用。"""
from backend.db.connection import connect
from . import repository
from .schemas import HistoryItem


def list_history() -> list[HistoryItem]:
    with connect() as conn:
        return repository.history(conn)
