"""独立连接写入检索历史。失败只返回 False，不影响调用方的检索结果。"""
import logging

from backend.db.connection import connect
from contracts import Mode
from . import repository

logger = logging.getLogger(__name__)
_MODES = {"keyword", "semantic"}


def _valid(query: str, mode: Mode, result_count: int, category_id: int | None) -> str | None:
    if not isinstance(query, str):
        return None
    text = query.strip()
    if not text or len(text) > 500:
        return None
    if mode not in _MODES:
        return None
    if isinstance(result_count, bool) or not isinstance(result_count, int) or result_count < 0:
        return None
    if category_id is not None:
        if isinstance(category_id, bool) or not isinstance(category_id, int) or category_id <= 0:
            return None
    return text


def record_search(query: str, mode: Mode, result_count: int, category_id: int | None = None) -> bool:
    text = _valid(query, mode, result_count, category_id)
    if text is None:
        return False
    try:
        with connect() as conn:
            repository.insert_history(conn, text, mode, result_count, category_id)
        return True
    except Exception:
        logger.warning(
            "检索历史写入失败，mode=%s result_count=%s",
            mode if isinstance(mode, str) else "invalid",
            result_count if isinstance(result_count, int) and not isinstance(result_count, bool) else -1,
        )
        return False
