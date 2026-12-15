"""E 的服务层保留原 history、statistics 入口，内部直接调用。"""
from contracts import PendingModule
from .schemas import HistoryItem


def list_history() -> list[HistoryItem]:
    raise PendingModule("待 E 实现历史查询")
