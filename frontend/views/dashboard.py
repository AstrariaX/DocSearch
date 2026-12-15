import streamlit as st
from frontend.api_client import request


def render() -> None:
    st.info("开发中 · E 负责首页、统计与历史")
    st.json(request("GET", "statistics"))
