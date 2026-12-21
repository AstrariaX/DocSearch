"""E 的历史、统计与页面契约测试。数据库用例依赖种子测试库。"""
import ast
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from backend.config import ROOT
from backend.db.connection import connect, require_test
from backend.module_E import history, repository, service, statistics
from contracts import Dashboard
from frontend import api_client


def test_frontend_boundary():
    source = ast.parse((ROOT / "frontend/views/dashboard.py").read_text(encoding="utf8"))
    names = []
    for node in ast.walk(source):
        if isinstance(node, ast.Import):
            names.extend(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module.split(".")[0])
    assert "backend" not in names and "contracts" not in names and "psycopg" not in names
    assert "db" not in names


@pytest.mark.mock
def test_dashboard_page_uses_http_only(monkeypatch):
    calls = []

    def fake(method, path, **kwargs):
        calls.append((method, path, kwargs))
        if path == "health":
            return {"status": "ok", "database": "connected", "pgvector": "mock", "version": "2.0", "mock": False}
        if path == "statistics":
            return {
                "documents": 0,
                "searches": 0,
                "by_category": {"未分类": 0},
                "by_tag": {},
                "by_mode": {"keyword": 0, "semantic": 0},
            }
        assert path == "history"
        return {"items": [], "page": 1, "page_size": 20, "total": 0}

    monkeypatch.setattr(api_client, "request", fake)
    ui = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=20)
    ui.run()
    assert not ui.exception
    assert any(path == "statistics" for _, path, _ in calls)
    assert any(path == "history" for _, path, _ in calls)
    assert any("没有文档和检索记录" in str(item.value) for item in ui.info)


def test_invalid_history_does_not_need_database():
    assert history.record_search(" ", "keyword", 1) is False
    assert history.record_search("事务", "other", 1) is False
    assert history.record_search("事务", "keyword", -1) is False
    assert history.record_search("事务", "semantic", 1, 0) is False


@pytest.mark.db
def test_seed_history_and_statistics():
    with connect() as conn:
        require_test(conn)
        seed = [item for item in repository.history(conn) if item.query in {"测试·事务", "测试·向量"}]
        assert {item.query: item.mode for item in seed} == {"测试·事务": "keyword", "测试·向量": "semantic"}
        assert all(item.searched_at.tzinfo is not None for item in seed)
        data = repository.statistics(conn)
        assert isinstance(data, Dashboard)
        assert data.documents >= 2 and data.searches >= 2
        assert data.by_category["测试·数据库"] >= 1
        assert data.by_category["测试·检索"] >= 1
        assert "未分类" in data.by_category
        assert data.by_tag["测试·课程"] >= 2
        assert data.by_tag["测试·索引"] >= 1
        assert data.by_mode["keyword"] >= 1 and data.by_mode["semantic"] >= 1
        assert data.searches == data.by_mode["keyword"] + data.by_mode["semantic"]


@pytest.mark.db
def test_history_order_and_python_api():
    marker = "E·顺序-" + uuid4().hex
    first = service.list_history()
    assert history.record_search(marker, "keyword", 0) is True
    items = service.list_history()
    assert len(items) == len(first) + 1
    stamps = [(item.searched_at, item.id) for item in items]
    assert stamps == sorted(stamps, reverse=True)
    newest = next(item for item in items if item.query == marker)
    assert newest.result_count == 0 and newest.category_id is None
    dashboard_data = statistics.get_dashboard_statistics()
    assert dashboard_data.searches == dashboard_data.by_mode["keyword"] + dashboard_data.by_mode["semantic"]


@pytest.mark.db
def test_record_search_failure_and_invalid():
    before = {(item.id, item.query) for item in service.list_history()}
    assert history.record_search("事务", "semantic", 1, 10**12) is False
    assert {(item.id, item.query) for item in service.list_history()} == before


@pytest.mark.db
def test_empty_category_uncategorized_and_distinct_tags():
    marker = "E-" + uuid4().hex[:8]
    empty_name = "空类-" + marker
    tag_a, tag_b = "标签甲-" + marker, "标签乙-" + marker
    with connect() as conn:
        require_test(conn)
        empty_id = conn.execute(
            "INSERT INTO categories(name) VALUES (%s) RETURNING id", (empty_name,)
        ).fetchone()[0]
        tag_ids = [
            conn.execute("INSERT INTO tags(name) VALUES (%s) RETURNING id", (name,)).fetchone()[0]
            for name in (tag_a, tag_b)
        ]
        doc_id = conn.execute(
            "INSERT INTO documents(filename, title, file_bytes) VALUES (%s, %s, %s) RETURNING id",
            (f"{marker}.txt", marker, marker.encode()),
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO document_tags(document_id, tag_id) VALUES (%s, %s), (%s, %s)",
            (doc_id, tag_ids[0], doc_id, tag_ids[1]),
        )
        data = repository.statistics(conn)
        assert data.by_category[empty_name] == 0
        assert data.by_category["未分类"] >= 1
        assert data.by_tag[tag_a] == 1 and data.by_tag[tag_b] == 1
        conn.execute("DELETE FROM documents WHERE id=%s", (doc_id,))
        conn.execute("DELETE FROM tags WHERE id = ANY(%s)", (tag_ids,))
        conn.execute("DELETE FROM categories WHERE id=%s", (empty_id,))
        after = repository.statistics(conn)
        assert empty_name not in after.by_category
        assert tag_a not in after.by_tag


@pytest.mark.db
def test_zero_document_database():
    with connect() as conn, conn.transaction(force_rollback=True):
        require_test(conn)
        conn.execute("DELETE FROM document_tags")
        conn.execute("DELETE FROM document_chunks")
        conn.execute("DELETE FROM search_history")
        conn.execute("DELETE FROM documents")
        data = repository.statistics(conn)
        assert data.documents == 0 and data.searches == 0
        assert data.by_mode == {"keyword": 0, "semantic": 0}
        assert all(count == 0 for count in data.by_category.values())
        assert all(count == 0 for count in data.by_tag.values())
        assert "未分类" in data.by_category
        assert repository.history(conn) == []


@pytest.mark.db
def test_http_history_page_and_dashboard_counts():
    from backend.main import app

    client = TestClient(app)
    history.record_search("E·分页-" + uuid4().hex, "semantic", 2)
    stats = client.get("/api/statistics")
    assert stats.status_code == 200 and stats.json()["error"] is None
    body = stats.json()["data"]
    assert set(body["by_mode"]) == {"keyword", "semantic"}
    assert "未分类" in body["by_category"]
    first = client.get("/api/history", params={"page": 1, "page_size": 1})
    assert first.status_code == 200
    page = first.json()["data"]
    assert page["page"] == 1 and page["page_size"] == 1 and page["total"] >= 1
    assert len(page["items"]) == 1
    beyond = client.get("/api/history", params={"page": page["total"] + 1, "page_size": 20})
    assert beyond.json()["data"]["items"] == []
