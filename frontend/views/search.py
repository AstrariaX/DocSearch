"""D 模块前端页面：双检索（关键词 / 语义 / 对照）与分类筛选。"""
import streamlit as st
from frontend import api_client

_STATE_KEY = "docsearch_d_last_search"
_MODE_OPTIONS = ("双检索对照", "关键词检索", "语义检索")


def _load_categories() -> tuple[list[dict], str | None]:
    try:
        items = api_client.request("GET", "categories")
        return items if isinstance(items, list) else [], None
    except api_client.ApiError as exc:
        return [], f"加载分类失败（状态 {exc.status}）：{exc}"


def _execute_mode(mode_key: str, payload: dict) -> tuple[list[dict] | None, str | None]:
    try:
        hits = api_client.request("POST", f"search/{mode_key}", json=payload)
        return hits if isinstance(hits, list) else [], None
    except api_client.ApiError as exc:
        return None, f"检索失败（状态 {exc.status}）：{exc}"


def _render_hits(title: str, hits: list[dict] | None, error: str | None, *, is_semantic: bool) -> None:
    st.subheader(title)
    if error:
        st.error(error)
        return
    if not hits:
        st.info("未命中匹配的文档分块。")
        return
    st.caption(f"共返回 {len(hits)} 条分块结果")
    for rank, hit in enumerate(hits, start=1):
        page_no = hit.get("page_no")
        page_label = f"第 {page_no} 页" if page_no is not None else "全文（TXT）"
        score = hit.get("similarity")
        score_text = f"相似度：{score:.4f}" if is_semantic and isinstance(score, (int, float)) else "字面子串匹配"
        with st.container(border=True):
            st.markdown(f"**#{rank} {hit.get('title', '未命名文档')}**")
            st.caption(
                f"文件：{hit.get('filename', '')} ｜ {page_label} ｜ "
                f"分块 #{hit.get('chunk_index', 0)} ｜ 文档 ID：{hit.get('document_id', '-')} ｜ {score_text}"
            )
            st.write(hit.get("content", ""))


def render() -> None:
    categories, cat_error = _load_categories()
    if cat_error:
        st.error(cat_error)

    category_options: list[tuple[int | None, str]] = [(None, "全部分类")] + [
        (int(item["id"]), f"{item['name']} (ID: {item['id']})") for item in categories
    ]

    with st.form("search_form"):
        query = st.text_input("检索词（1–500 字）", max_chars=500, placeholder="例如：事务、索引、向量")
        col1, col2, col3 = st.columns([2, 2, 1])
        with col1:
            mode = st.selectbox("检索方式", _MODE_OPTIONS, index=0)
        with col2:
            selected_category = st.selectbox(
                "按分类筛选",
                options=category_options,
                format_func=lambda opt: opt[1],
            )
        with col3:
            limit = st.number_input("Top-K", min_value=1, max_value=50, value=5, step=1)
        submitted = st.form_submit_button("开始检索", type="primary")

    if submitted:
        cleaned = query.strip()
        if not cleaned:
            st.warning("请输入非空检索词后再提交。")
        else:
            category_id, category_label = selected_category
            payload = {"query": cleaned, "category_id": category_id, "limit": int(limit)}
            record: dict = {
                "query": cleaned,
                "mode": mode,
                "category_label": category_label,
                "limit": int(limit),
                "keyword": None,
                "semantic": None,
            }
            if mode in ("双检索对照", "关键词检索"):
                record["keyword"] = _execute_mode("keyword", payload)
            if mode in ("双检索对照", "语义检索"):
                record["semantic"] = _execute_mode("semantic", payload)
            st.session_state[_STATE_KEY] = record

    last = st.session_state.get(_STATE_KEY)
    if not last:
        st.caption("提交检索后展示结果；页面刷新或重绘不会重复触发检索请求。")
        return

    st.caption(
        f"当前结果：检索词「{last['query']}」｜ 方式：{last['mode']} ｜ "
        f"分类：{last['category_label']} ｜ Top-{last['limit']}"
    )
    if last["mode"] == "双检索对照":
        left, right = st.columns(2)
        with left:
            kw_hits, kw_err = last["keyword"]
            _render_hits("关键词检索 Top-K", kw_hits, kw_err, is_semantic=False)
        with right:
            sem_hits, sem_err = last["semantic"]
            _render_hits("语义检索 Top-K（1 - 余弦距离）", sem_hits, sem_err, is_semantic=True)
    elif last["mode"] == "关键词检索":
        kw_hits, kw_err = last["keyword"]
        _render_hits("关键词检索 Top-K", kw_hits, kw_err, is_semantic=False)
    else:
        sem_hits, sem_err = last["semantic"]
        _render_hits("语义检索 Top-K（1 - 余弦距离）", sem_hits, sem_err, is_semantic=True)

