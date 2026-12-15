import streamlit as st
from frontend.api_client import request


def render() -> None:
    st.info("开发中 · B 负责上传、分类、标签和文档管理")
    categories = request("GET", "categories")
    st.caption(f"已从 API 读取 {len(categories)} 个分类")
    if categories:
        st.dataframe(categories, hide_index=True)
