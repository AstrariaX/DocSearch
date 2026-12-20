"""首页：仅通过 frontend.api_client 读取统计与历史，不访问后端或数据库。"""
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st
from frontend import api_client

_SHANGHAI = ZoneInfo("Asia/Shanghai")
_MODE_LABEL = {"keyword": "关键词", "semantic": "语义"}


def _call(path: str, error_context: str, **kwargs):
    try:
        return True, api_client.request("GET", path, **kwargs)
    except api_client.ApiError as exc:
        st.error(f"{error_context}失败（HTTP {exc.status}）：{exc}")
        return False, None


def _shanghai(value: str) -> str:
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return stamp.astimezone(_SHANGHAI).strftime("%Y-%m-%d %H:%M:%S")


def _metric_maps(data: dict[str, int]) -> list[dict]:
    return [{"名称": name, "文档数": count} for name, count in data.items()]


def render() -> None:
    ok_stats, stats = _call("statistics", "读取统计")
    if not ok_stats:
        return
    history_page = st.session_state.setdefault("history_page", 1)
    page_size = 20
    ok_history, history = _call(
        "history",
        "读取检索历史",
        params={"page": history_page, "page_size": page_size},
    )
    if not ok_history:
        return

    st.caption("统计来自 PostgreSQL 当前总量。分类和标签按文档去重，空分类与未引用标签也会显示。")
    col_docs, col_searches, col_keyword, col_semantic = st.columns(4)
    col_docs.metric("文档总数", stats["documents"])
    col_searches.metric("检索次数", stats["searches"])
    col_keyword.metric("关键词检索", stats["by_mode"].get("keyword", 0))
    col_semantic.metric("语义检索", stats["by_mode"].get("semantic", 0))

    if stats["documents"] == 0 and stats["searches"] == 0:
        st.info("当前库中还没有文档和检索记录。完成上传或检索后，这里会显示分类、标签与历史。")
    else:
        st.success("已读取当前库的统计与历史。")

    left, right = st.columns(2)
    with left:
        st.subheader("按分类统计")
        st.bar_chart(stats["by_category"])
        st.dataframe(_metric_maps(stats["by_category"]), hide_index=True, use_container_width=True)
    with right:
        st.subheader("按标签统计")
        if stats["by_tag"]:
            st.bar_chart(stats["by_tag"])
            st.dataframe(_metric_maps(stats["by_tag"]), hide_index=True, use_container_width=True)
        else:
            st.info("当前还没有标签。")

    st.subheader("按检索方式统计")
    st.bar_chart({_MODE_LABEL.get(mode, mode): count for mode, count in stats["by_mode"].items()})

    st.subheader("检索历史")
    total = history["total"]
    page = history["page"]
    page_size = history["page_size"]
    last_page = max(1, (total + page_size - 1) // page_size) if total else 1
    if history_page > last_page:
        st.session_state.history_page = last_page
        st.rerun()

    prev_col, info_col, next_col = st.columns([1, 2, 1])
    if prev_col.button("上一页", disabled=page <= 1, key="history_prev"):
        st.session_state.history_page = page - 1
        st.rerun()
    info_col.caption(f"第 {page} / {last_page} 页，共 {total} 条")
    if next_col.button("下一页", disabled=page >= last_page, key="history_next"):
        st.session_state.history_page = page + 1
        st.rerun()

    if not history["items"]:
        st.info("本页没有历史记录。" if total == 0 else "该页没有更多历史记录。")
        return

    rows = []
    for item in history["items"]:
        rows.append({
            "编号": item["id"],
            "检索词": item["query"],
            "方式": _MODE_LABEL.get(item["mode"], item["mode"]),
            "分类编号": item["category_id"] if item["category_id"] is not None else "未筛选",
            "返回块数": item["result_count"],
            "检索时间": _shanghai(item["searched_at"]),
        })
    st.dataframe(rows, hide_index=True, use_container_width=True)
