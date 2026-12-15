"""纯开发用静态响应。单独启动 python -m uvicorn mocks.http:app --port 8001。"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="仅测试 · 固定示例，不写数据库")
STAMP = "2026-12-15T00:00:00Z"
DOC = dict(id=1, filename="database.txt", title="测试·database.txt", category_id=1,
           tag_ids=[1], created_at=STAMP)
LABEL = dict(id=1, name="测试·数据库")
HISTORY = dict(id=1, query="事务", mode="keyword", category_id=None, result_count=1, searched_at=STAMP)
EXAMPLES = {
    "health": dict(status="ok", version="2.0", mock=True, database="connected", pgvector="mock"),
    "categories": [LABEL],
    "tags": [dict(id=1, name="测试·课程")],
    "statistics": dict(documents=1, searches=1, by_category={"测试·数据库": 1, "未分类": 0},
                       by_tag={"测试·课程": 1}, by_mode={"keyword": 1, "semantic": 0}),
}


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def example(path: str, request: Request):
    method = request.method
    status, data = 200, None
    group, _, key = path.partition("/")
    if method == "GET" and path in EXAMPLES:
        data = EXAMPLES[path]
    elif method == "GET" and path in ("history", "documents"):
        page = int(request.query_params.get("page", 1))
        size = int(request.query_params.get("page_size", 20))
        item = DOC if path == "documents" else HISTORY
        data = dict(items=[item] if page == 1 else [], page=page, page_size=size, total=1)
    elif method == "GET" and group == "documents" and key.isdigit():
        data = dict(DOC, id=int(key))
    elif method == "POST" and path in ("search/keyword", "search/semantic"):
        data = [dict(document_id=1, filename=DOC["filename"], title=DOC["title"], chunk_index=0,
                     page_no=None, content="模拟·事务", similarity=None if key == "keyword" else 1.0)]
    elif method == "POST" and path in ("categories", "tags", "documents"):
        status, data = 201, {"id": 2}
    elif method in ("DELETE", "PUT") and key.isdigit() and group in ("documents", "categories", "tags"):
        pass
    else:
        return JSONResponse(dict(data=None, error=dict(code="NOT_FOUND", message="无模拟样本")), 404)
    return JSONResponse(dict(data=data, error=None), status, headers={"X-DocSearch-Mock": "1"})
