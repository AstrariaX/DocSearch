"""python -m streamlit run frontend/app.py"""
import streamlit as st
from frontend.api_client import ApiError, request
from frontend.views import dashboard, documents, search

st.set_page_config(page_title="DocSearch · 文档库", page_icon="📚", layout="wide")
st.sidebar.title("DocSearch")
routes = {"首页与统计": dashboard, "文档管理": documents, "智能检索": search}
name = st.sidebar.radio("工作区", list(routes))
st.sidebar.caption("Streamlit → FastAPI → PostgreSQL")
st.title(name)
try:
    state = request("GET", "health")
    if state["mock"]:
        st.warning("模拟 API · 仅供开发，不保存数据，不代表真实检索结果")
    else:
        st.sidebar.success(f"API {state['version']} 已连接 · pgvector {state['pgvector']}")
    routes[name].render()
except ApiError as exc:
    st.warning(str(exc))
    if exc.status == 0:
        st.caption("在项目根目录启动 python -m uvicorn backend.main:app")
st.sidebar.button("刷新连接")
