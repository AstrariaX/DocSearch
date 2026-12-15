import streamlit as st
from frontend.api_client import request


def render() -> None:
    st.info("开发中 · D 负责关键词和语义检索")
    with st.form("search"):
        query = st.text_input("检索词")
        if st.form_submit_button("检查关键词接口") and query.strip():
            st.json(request("POST", "search/keyword", json={"query": query}))
