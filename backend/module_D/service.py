"""D 模块服务层：参数校验、调用向量编码、组织只读查询并异步容错记录搜索历史。"""
import logging

from backend.db.connection import connect
from backend.module_C import embeddings
from backend.module_E import history
from contracts import Hit, Mode
from . import repository

logger = logging.getLogger(__name__)


def _validate_inputs(query: str, category_id: int | None, limit: int) -> tuple[str, int | None, int]:
    if not isinstance(query, str):
        raise ValueError("检索词须为字符串")
    cleaned = query.strip()
    if not cleaned or len(cleaned) > 500:
        raise ValueError("检索词去空白后须为 1–500 字")
    if isinstance(limit, bool) or not isinstance(limit, int) or not (1 <= limit <= 50):
        raise ValueError("limit 须为 1–50 的整数")
    if category_id is not None:
        if isinstance(category_id, bool) or not isinstance(category_id, int) or category_id <= 0:
            raise ValueError("category_id 须为正整数或 None")
    return cleaned, category_id, limit


def _record_history_safely(query: str, mode: Mode, result_count: int, category_id: int | None) -> None:
    """在读事务结束后独立记录历史；历史写入失败仅记录脱敏警告，不影响检索返回。"""
    try:
        recorded = history.record_search(query, mode, result_count, category_id)
        if not recorded:
            logger.warning("搜索历史未记录：mode=%s result_count=%d", mode, result_count)
    except Exception as exc:
        logger.warning(
            "记录搜索历史异常已忽略：mode=%s result_count=%d error=%s",
            mode,
            result_count,
            type(exc).__name__,
        )


def keyword_search(query: str, category_id: int | None = None, limit: int = 5) -> list[Hit]:
    cleaned, cat_id, top_k = _validate_inputs(query, category_id, limit)
    history_category_id = cat_id
    with connect() as conn:
        if cat_id is not None and not repository.category_exists(conn, cat_id):
            hits: list[Hit] = []
            history_category_id = None
        else:
            hits = repository.keyword(conn, cleaned, cat_id, top_k)
    _record_history_safely(cleaned, "keyword", len(hits), history_category_id)
    return hits


def semantic_search(query: str, category_id: int | None = None, limit: int = 5) -> list[Hit]:
    cleaned, cat_id, top_k = _validate_inputs(query, category_id, limit)
    query_vector = embeddings.embed_query(cleaned)
    history_category_id = cat_id
    with connect() as conn:
        if cat_id is not None and not repository.category_exists(conn, cat_id):
            hits: list[Hit] = []
            history_category_id = None
        else:
            hits = repository.semantic(conn, query_vector, cat_id, top_k)
    _record_history_safely(cleaned, "semantic", len(hits), history_category_id)
    return hits

