"""Streamlit 唯一外部接口。只读取服务地址，不加载后端配置。"""
import os
import httpx


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def request(method: str, path: str, **kwargs):
    base = os.getenv("DOCSEARCH_API_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        with httpx.Client(base_url=base, timeout=httpx.Timeout(120, connect=3), trust_env=False) as client:
            response = client.request(method, "/api/" + path.lstrip("/"), **kwargs)
        body = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ApiError(0, "无法访问后端，请检查 API 地址和服务状态") from exc
    if not isinstance(body, dict) or not {"data", "error"} <= body.keys():
        raise ApiError(response.status_code, "响应格式不符合 DocSearch 契约")
    if response.is_error or body["error"]:
        raise ApiError(response.status_code, (body["error"] or {}).get("message", "请求失败"))
    return body["data"]


def upload(content: bytes, filename: str, title: str, category_id: int | None = None,
           tag_ids: tuple[int, ...] = ()):
    data = {"title": title, "tag_ids": [str(i) for i in tag_ids]}
    if category_id is not None:
        data["category_id"] = str(category_id)
    return request("POST", "documents", data=data, files={"file": (filename, content)})
