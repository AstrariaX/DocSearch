"""Document and dictionary management through the public HTTP API only."""
import streamlit as st

from frontend.api_client import ApiError, request, upload

PAGE_SIZE = 20


def _notify(message: str) -> None:
    # 提交后会立即重绘，将成功提示保留到下一次渲染。
    st.session_state["document_notice"] = message


def _call(action, error_context: str):
    try:
        return True, action()
    except ApiError as exc:
        st.error(f"{error_context}失败（HTTP {exc.status}）：{exc}")
        return False, None


def _load_labels(path: str, label: str) -> list[dict]:
    succeeded, result = _call(lambda: request("GET", path), f"读取{label}")
    return result if succeeded and isinstance(result, list) else []


def _label_text(options: list[dict], value: int | None) -> str:
    if value is None:
        return "未分类"
    for item in options:
        if item["id"] == value:
            return item["name"]
    return f"已删除的分类（{value}）"


def _document_option(document: dict) -> str:
    return f"{document['title']} · {document['filename']} · #{document['id']}"


def _upload_panel(categories: list[dict], tags: list[dict]) -> None:
    st.subheader("上传文档")
    category_options = [None, *(item["id"] for item in categories)]
    tag_options = [item["id"] for item in tags]
    with st.form("document_upload", clear_on_submit=True):
        file = st.file_uploader("PDF 或 UTF-8 TXT", type=["pdf", "txt"])
        title = st.text_input("标题", max_chars=200)
        category_id = st.selectbox(
            "分类", category_options, format_func=lambda value: _label_text(categories, value)
        )
        tag_ids = st.multiselect(
            "标签", tag_options,
            format_func=lambda value: next(
                (item["name"] for item in tags if item["id"] == value), str(value)
            ),
        )
        submitted = st.form_submit_button("上传")
    if submitted:
        if file is None:
            st.warning("请选择文件")
            return
        succeeded, result = _call(
            lambda: upload(file.getvalue(), file.name, title, category_id, tuple(tag_ids)),
            "上传文档",
        )
        if succeeded:
            _notify(f"上传成功，文档编号为 {result['id']}")
            st.rerun()


def _document_panel(categories: list[dict], tags: list[dict]) -> None:
    st.subheader("文档列表与详情")
    page = st.number_input("页码", min_value=1, value=1, step=1, key="documents_page")
    succeeded, page_data = _call(
        lambda: request("GET", "documents", params={"page": page, "page_size": PAGE_SIZE}),
        "读取文档列表",
    )
    if not succeeded:
        return
    documents = page_data["items"]
    st.caption(f"共 {page_data['total']} 篇文档，每页 {PAGE_SIZE} 篇")
    if not documents:
        st.info("此页没有文档")
        return
    st.dataframe(
        [
            {
                "编号": item["id"],
                "标题": item["title"],
                "文件名": item["filename"],
                "分类": _label_text(categories, item["category_id"]),
                "标签编号": ", ".join(map(str, item["tag_ids"])),
                "创建时间": item["created_at"],
            }
            for item in documents
        ],
        hide_index=True,
        width="stretch",
    )

    selected_id = st.selectbox(
        "查看或编辑文档",
        [item["id"] for item in documents],
        format_func=lambda value: next(
            (_document_option(item) for item in documents if item["id"] == value), str(value)
        ),
    )
    detail_ok, document = _call(
        lambda: request("GET", f"documents/{selected_id}"), "读取文档详情"
    )
    if not detail_ok:
        return
    st.caption(f"创建时间：{document['created_at']}")
    category_options = [None, *(item["id"] for item in categories)]
    current_category = document["category_id"]
    category_index = category_options.index(current_category) if current_category in category_options else 0
    tag_options = [item["id"] for item in tags]
    current_tags = [tag_id for tag_id in document["tag_ids"] if tag_id in tag_options]

    with st.form(f"document_edit_{selected_id}"):
        title = st.text_input("标题", value=document["title"], max_chars=200)
        category_id = st.selectbox(
            "分类", category_options, index=category_index,
            format_func=lambda value: _label_text(categories, value),
        )
        tag_ids = st.multiselect(
            "标签", tag_options, default=current_tags,
            format_func=lambda value: next(
                (item["name"] for item in tags if item["id"] == value), str(value)
            ),
        )
        updated = st.form_submit_button("保存文档信息")
    if updated:
        succeeded, _ = _call(
            lambda: request(
                "PUT", f"documents/{selected_id}",
                json={"title": title, "category_id": category_id, "tag_ids": tag_ids},
            ),
            "更新文档",
        )
        if succeeded:
            _notify("文档信息已更新")
            st.rerun()

    with st.form(f"document_delete_{selected_id}"):
        confirmed = st.checkbox("确认删除这篇文档", key=f"confirm_document_delete_{selected_id}")
        deleted = st.form_submit_button("删除文档")
    if deleted:
        if not confirmed:
            st.warning("请先勾选确认框")
            return
        succeeded, _ = _call(
            lambda: request("DELETE", f"documents/{selected_id}"), "删除文档"
        )
        if succeeded:
            _notify("文档及其分块和标签关联已删除")
            st.rerun()


def _dictionary_panel(path: str, label: str, maximum: int,
                      items: list[dict]) -> None:
    st.subheader(f"{label}管理")
    with st.form(f"create_{path}", clear_on_submit=True):
        name = st.text_input(f"新{label}名称", max_chars=maximum)
        created = st.form_submit_button(f"创建{label}")
    if created:
        succeeded, result = _call(
            lambda: request("POST", path, json={"name": name}), f"创建{label}"
        )
        if succeeded:
            _notify(f"{label}已创建，编号为 {result['id']}")
            st.rerun()

    if not items:
        st.info(f"当前没有{label}")
        return
    for item in items:
        with st.expander(f"{item['name']} · #{item['id']}"):
            with st.form(f"rename_{path}_{item['id']}"):
                new_name = st.text_input(
                    f"{label}名称", value=item["name"], max_chars=maximum,
                    key=f"name_{path}_{item['id']}",
                )
                renamed = st.form_submit_button(f"保存{label}名称")
            if renamed:
                succeeded, _ = _call(
                    lambda: request(
                        "PUT", f"{path}/{item['id']}", json={"name": new_name}
                    ),
                    f"修改{label}",
                )
                if succeeded:
                    _notify(f"{label}名称已更新")
                    st.rerun()

            with st.form(f"delete_{path}_{item['id']}"):
                confirmed = st.checkbox(
                    f"确认删除此{label}", key=f"confirm_{path}_{item['id']}"
                )
                deleted = st.form_submit_button(f"删除{label}")
            if deleted:
                if not confirmed:
                    st.warning("请先勾选确认框")
                    continue
                succeeded, _ = _call(
                    lambda: request("DELETE", f"{path}/{item['id']}"), f"删除{label}"
                )
                if succeeded:
                    if path == "categories":
                        _notify("分类已删除，原文档已变为未分类")
                    else:
                        _notify("标签及其文档关联已删除")
                    st.rerun()


def render() -> None:
    notice = st.session_state.pop("document_notice", None)
    if notice:
        st.success(notice)
    categories = _load_labels("categories", "分类")
    tags = _load_labels("tags", "标签")

    upload_tab, documents_tab, categories_tab, tags_tab = st.tabs(
        ["上传", "文档", "分类", "标签"]
    )
    with upload_tab:
        _upload_panel(categories, tags)
    with documents_tab:
        _document_panel(categories, tags)
    with categories_tab:
        _dictionary_panel("categories", "分类", 80, categories)
    with tags_tab:
        _dictionary_panel("tags", "标签", 40, tags)
