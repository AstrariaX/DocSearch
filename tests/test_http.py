"""A 的 HTTP 边界测试。替换服务，不实现成员业务。"""
import ast
import json
from pathlib import Path
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend import health
from backend.module_B import service as b
from backend.module_D import service as d
from backend.module_E import service as e
from contracts import Document, Hit, PendingModule, ModelError
from mocks.http import app as mock_app

client = TestClient(app)
prefix = "/api/"


def test_layer_boundaries():
    for file in Path("frontend").rglob("*.py"):
        tree = ast.parse(file.read_text(encoding="utf8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [n.name for n in node.names]
                assert not any(n.split(".")[0] in {"backend", "db", "config", "contracts", "psycopg", "mocks"}
                               or n.startswith("module_") for n in names), file
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                assert not any(key in node.value.upper() for key in ("SELECT ", "INSERT INTO ", "DELETE FROM ", "DB_PASSWORD"))
    for file in Path("backend").glob("module_*/controller.py"):
        body = file.read_text(encoding="utf8")
        assert "repository" not in body and ".execute(" not in body


def test_openapi():
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert sum(map(len, paths.values())) == 18
    assert json.loads(Path("docs/openapi.json").read_text(encoding="utf8")) == app.openapi()
    assert "multipart/form-data" in paths["/api/documents"]["post"]["requestBody"]["content"]
    assert "422" in paths["/api/search/keyword"]["post"]["responses"]


@pytest.mark.parametrize("path", ["documents?page=0", "history?page_size=101", "documents/-1"])
def test_invalid_get(path):
    r = client.get(prefix + path)
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION"


@pytest.mark.parametrize("body", [{"query": " "}, {"query": "x", "limit": 51}, {"query": "x", "foo": 2}])
def test_bad_search(body):
    r = client.post("/api/search/semantic", json=body)
    assert r.status_code == 422 and r.json()["data"] is None


def test_multipart(monkeypatch):
    seen = []
    def accept(*args):
        seen.append(args)
        return 9
    monkeypatch.setattr(b, "upload_document", accept)
    r = client.post("/api/documents", files={"file": ("path/demo.txt", b"abc")},
                    data={"title": " test ", "category_id": "3", "tag_ids": ["5", "1", "5"]})
    assert r.status_code == 201 and r.json() == {"data": {"id": 9}, "error": None}
    assert seen == [(b"abc", "demo.txt", "test", 3, (1, 5))]
    assert client.post("/api/documents", files={"file": ("demo.pdf", b"")}, data={"title":"t"}).status_code == 422


def test_search_and_page(monkeypatch):
    def keyword(query, category_id, limit):
        assert (query, category_id, limit) == ("事务", None, 5)
        return [Hit(1, "a.txt", "a", 0, None, query, None)]
    monkeypatch.setattr(d, "keyword_search", keyword)
    r = client.post("/api/search/keyword", json={"query":" 事务 "})
    assert r.status_code == 200 and r.json()["data"][0]["page_no"] is None
    monkeypatch.setattr(b, "list_documents", lambda: [
        Document(1, "a.txt", "a", None, (), datetime.now(timezone.utc))])
    assert client.get("/api/documents?page=2").json()["data"] == dict(items=[], total=1, page=2, page_size=20)


@pytest.mark.parametrize("kind,status", [(PendingModule,501), (ModelError,503), (LookupError,404), (ValueError,400)])
def test_errors(monkeypatch, kind, status):
    def fail():
        raise kind("private-message")
    monkeypatch.setattr(e, "list_history", fail)
    r = client.get("/api/history")
    assert r.status_code == status and r.json()["error"] and "private-message" not in r.text


@pytest.mark.mock
def test_development_server():
    demo = TestClient(mock_app)
    assert demo.get("/api/health").json()["data"]["mock"] is True
    for url in ["categories", "tags", "documents", "history", "statistics"]:
        r = demo.get(prefix + url)
        assert r.headers["X-DocSearch-Mock"] == "1" and r.json()["data"]
    assert demo.post("/api/search/semantic", json={"query":"事务"}).json()["data"][0]["similarity"] == 1


@pytest.mark.db
def test_real_api():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["data"]["mock"] is False
    names = [item["name"] for item in client.get("/api/categories").json()["data"]]
    assert "测试·数据库" in names
