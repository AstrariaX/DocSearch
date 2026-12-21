"""D 模块单元测试、前端 AppTest 与数据库集成测试。"""
from contextlib import contextmanager
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from backend.config import ROOT
from backend.db.connection import connect, require_test, vector_param
from backend.main import app
from backend.module_C import embeddings
from backend.module_D import repository, service
from backend.module_E import history
from contracts import DIM, Hit
from mocks import c as mock_c, e as mock_e


# ---------------------------------------------------------------------------
# 1. 不依赖数据库的单元测试（参数校验、容错、契约与前端交互）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "query,category_id,limit",
    [
        ("", None, 5),
        ("   \t\n ", None, 5),
        ("a" * 501, None, 5),
        ("事务", None, 0),
        ("事务", None, 51),
        ("事务", None, True),
        ("事务", 0, 5),
        ("事务", -3, 5),
        ("事务", True, 5),
    ],
)
def test_service_input_validation(query, category_id, limit):
    with pytest.raises(ValueError):
        service.keyword_search(query, category_id=category_id, limit=limit)
    with pytest.raises(ValueError):
        service.semantic_search(query, category_id=category_id, limit=limit)


@pytest.mark.mock
def test_service_records_history_and_tolerates_history_failure(monkeypatch):
    @contextmanager
    def fake_connect():
        yield object()

    sample_hit = Hit(1, "database.txt", "测试·database.txt", 0, None, "事务原子性", None)
    monkeypatch.setattr(service, "connect", fake_connect)
    monkeypatch.setattr(repository, "keyword", lambda conn, q, cat, lim: [sample_hit])

    mock_e.calls.clear()
    monkeypatch.setattr(history, "record_search", mock_e.record_search)
    hits = service.keyword_search("  事务  ", category_id=None, limit=3)
    assert hits == [sample_hit]
    assert mock_e.calls == [("事务", "keyword", 1, None)]

    def broken_record(*args, **kwargs):
        raise RuntimeError("history unavailable")

    monkeypatch.setattr(history, "record_search", broken_record)
    assert service.keyword_search("事务", category_id=None, limit=3) == [sample_hit]


@pytest.mark.mock
def test_service_nonexistent_category_records_none(monkeypatch):
    @contextmanager
    def fake_connect():
        yield object()

    monkeypatch.setattr(service, "connect", fake_connect)
    monkeypatch.setattr(repository, "category_exists", lambda conn, cid: False)
    monkeypatch.setattr(embeddings, "embed_query", mock_c.embed_query)
    mock_e.calls.clear()
    monkeypatch.setattr(history, "record_search", mock_e.record_search)

    assert service.keyword_search("事务", category_id=999999, limit=5) == []
    assert service.semantic_search("向量", category_id=999999, limit=5) == []
    assert mock_e.calls == [
        ("事务", "keyword", 0, None),
        ("向量", "semantic", 0, None),
    ]


@pytest.mark.mock
def test_http_search_endpoints(monkeypatch):
    client = TestClient(app)
    expected = [Hit(2, "index.pdf", "测试·index.pdf", 1, 2, "Cosine distance", 0.9876)]
    monkeypatch.setattr(service, "semantic_search", lambda query, category_id, limit: expected)

    res = client.post("/api/search/semantic", json={"query": " 向量 ", "category_id": 1, "limit": 3})
    assert res.status_code == 200
    body = res.json()
    assert body["error"] is None
    assert len(body["data"]) == 1
    assert body["data"][0]["filename"] == "index.pdf"
    assert body["data"][0]["page_no"] == 2
    assert body["data"][0]["similarity"] == pytest.approx(0.9876)


@pytest.mark.mock
def test_frontend_search_comparison_and_no_duplicate_on_rerun(monkeypatch):
    from frontend import api_client

    calls: list[tuple[str, str, dict | None]] = []

    def fake_request(method: str, path: str, **kwargs):
        calls.append((method, path, kwargs.get("json")))
        if path == "health":
            return {"status": "ok", "database": "connected", "pgvector": "0.8.0", "version": "2.0", "mock": False}
        if path == "statistics":
            return {"documents": 2, "searches": 2, "by_category": {}, "by_tag": {}, "by_mode": {"keyword": 1, "semantic": 1}}
        if path == "categories":
            return [{"id": 1, "name": "测试·数据库"}, {"id": 2, "name": "测试·检索"}]
        if path == "search/keyword":
            return [
                {
                    "document_id": 1,
                    "filename": "database.txt",
                    "title": "测试·database.txt",
                    "chunk_index": 0,
                    "page_no": None,
                    "content": "数据库事务把多条写入组合成原子操作。",
                    "similarity": None,
                }
            ]
        if path == "search/semantic":
            return [
                {
                    "document_id": 2,
                    "filename": "index.pdf",
                    "title": "测试·index.pdf",
                    "chunk_index": 1,
                    "page_no": 2,
                    "content": "Cosine distance ranks vectors.",
                    "similarity": 1.0,
                }
            ]
        raise AssertionError(f"unexpected path: {path}")

    monkeypatch.setattr(api_client, "request", fake_request)
    ui = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=20).run()
    ui.radio[0].set_value("智能检索").run()
    assert not ui.exception

    search_calls_before = [c for c in calls if c[1].startswith("search/")]
    assert search_calls_before == []

    ui.text_input[0].set_value("向量").run()
    ui.button[0].click().run()
    assert not ui.exception

    search_calls_after_submit = [c for c in calls if c[1].startswith("search/")]
    assert len(search_calls_after_submit) == 2
    assert {c[1] for c in search_calls_after_submit} == {"search/keyword", "search/semantic"}

    # 页面重绘不应重复触发搜索接口
    ui.run()
    assert not ui.exception
    search_calls_after_rerun = [c for c in calls if c[1].startswith("search/")]
    assert len(search_calls_after_rerun) == 2


@pytest.mark.mock
def test_frontend_renders_api_error_instead_of_empty(monkeypatch):
    from frontend import api_client

    def fake_request(method: str, path: str, **kwargs):
        if path == "health":
            return {"status": "ok", "database": "connected", "pgvector": "0.8.0", "version": "2.0", "mock": False}
        if path == "statistics":
            return {"documents": 2, "searches": 2, "by_category": {}, "by_tag": {}, "by_mode": {"keyword": 1, "semantic": 1}}
        if path == "categories":
            return [{"id": 1, "name": "测试·数据库"}]
        if path.startswith("search/"):
            raise api_client.ApiError(503, "数据库或模型暂不可用")
        raise AssertionError(f"unexpected path: {path}")

    monkeypatch.setattr(api_client, "request", fake_request)
    ui = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=20).run()
    ui.radio[0].set_value("智能检索").run()
    ui.text_input[0].set_value("向量").run()
    ui.button[0].click().run()
    assert not ui.exception
    assert len(ui.error) >= 1
    assert any("503" in err.value for err in ui.error)


# ---------------------------------------------------------------------------
# 2. 数据库集成测试（需 --db 与已初始化并载入种子的 docsearch_test）
# ---------------------------------------------------------------------------


def _basis_vector(axis: int) -> list[float]:
    return [1.0 if i == axis else 0.0 for i in range(DIM)]


@pytest.mark.db
@pytest.mark.mock
def test_db_seed_keyword_and_semantic(monkeypatch):
    monkeypatch.setattr(embeddings, "embed_query", mock_c.embed_query)
    mock_e.calls.clear()
    monkeypatch.setattr(history, "record_search", mock_e.record_search)

    vec_hits = service.semantic_search("向量", limit=5)
    assert vec_hits[0].filename == "index.pdf"
    assert vec_hits[0].page_no == 2
    assert vec_hits[0].chunk_index == 1
    assert vec_hits[0].similarity == pytest.approx(1.0)

    idx_hits = service.semantic_search("索引", limit=5)
    assert idx_hits[0].filename == "index.pdf"
    assert idx_hits[0].page_no == 1
    assert idx_hits[0].chunk_index == 0
    assert idx_hits[0].similarity == pytest.approx(1.0)

    txt_hits = service.semantic_search("事务", limit=5)
    assert txt_hits[0].filename == "database.txt"
    assert txt_hits[0].page_no is None
    assert txt_hits[0].similarity == pytest.approx(1.0)

    kw_hits = service.keyword_search("cosine", limit=5)
    assert any(h.filename == "index.pdf" and h.page_no == 2 and h.similarity is None for h in kw_hits)

    assert len(mock_e.calls) == 4


@pytest.mark.db
@pytest.mark.mock
def test_db_literal_wildcards_tie_breaking_category_and_zero_hits(monkeypatch):
    monkeypatch.setattr(embeddings, "embed_query", mock_c.embed_query)
    mock_e.calls.clear()
    monkeypatch.setattr(history, "record_search", mock_e.record_search)

    token = uuid4().hex[:8]
    cat_a = cat_b = doc_1 = doc_2 = None
    try:
        with connect() as conn:
            require_test(conn)
            cat_a = conn.execute(
                "INSERT INTO categories(name) VALUES (%s) RETURNING id",
                (f"D测试分类A_{token}",),
            ).fetchone()[0]
            cat_b = conn.execute(
                "INSERT INTO categories(name) VALUES (%s) RETURNING id",
                (f"D测试分类B_{token}",),
            ).fetchone()[0]
            doc_1 = conn.execute(
                "INSERT INTO documents(filename, title, category_id, file_bytes) VALUES (%s, %s, %s, %s) RETURNING id",
                (f"d1_{token}.txt", f"文档1_{token}", cat_a, f"b1_{token}".encode()),
            ).fetchone()[0]
            doc_2 = conn.execute(
                "INSERT INTO documents(filename, title, category_id, file_bytes) VALUES (%s, %s, %s, %s) RETURNING id",
                (f"d2_{token}.txt", f"文档2_{token}", cat_b, f"b2_{token}".encode()),
            ).fetchone()[0]

            v10 = vector_param(_basis_vector(10))
            v11 = vector_param(_basis_vector(11))
            # 1) 字面 % 与 _ 匹配测试
            c_lit = conn.execute(
                """INSERT INTO document_chunks(document_id, chunk_index, page_no, content, embedding)
                   VALUES (%s, 0, NULL, %s, %s::vector) RETURNING id""",
                (doc_1, f"ratio 100% and sql_like {token}", v10),
            ).fetchone()[0]
            conn.execute(
                """INSERT INTO document_chunks(document_id, chunk_index, page_no, content, embedding)
                   VALUES (%s, 1, NULL, %s, %s::vector)""",
                (doc_1, f"ratio 1000 and sqlXlike {token}", v11),
            )
            # 2) 首次出现位置与并列按块 id 升序测试
            c_late = conn.execute(
                """INSERT INTO document_chunks(document_id, chunk_index, page_no, content, embedding)
                   VALUES (%s, 2, NULL, %s, %s::vector) RETURNING id""",
                (doc_1, f"prefix_padding tie_{token}", v10),
            ).fetchone()[0]
            c_early_1 = conn.execute(
                """INSERT INTO document_chunks(document_id, chunk_index, page_no, content, embedding)
                   VALUES (%s, 3, NULL, %s, %s::vector) RETURNING id""",
                (doc_1, f"tie_{token} first", v10),
            ).fetchone()[0]
            c_early_2 = conn.execute(
                """INSERT INTO document_chunks(document_id, chunk_index, page_no, content, embedding)
                   VALUES (%s, 0, NULL, %s, %s::vector) RETURNING id""",
                (doc_2, f"tie_{token} second", v10),
            ).fetchone()[0]
            assert c_early_1 < c_early_2 and c_lit < c_late

        # 字面 % 与 _
        pct_hits = service.keyword_search(f"100% and sql_like {token}", limit=5)
        assert len(pct_hits) == 1 and pct_hits[0].document_id == doc_1 and pct_hits[0].chunk_index == 0

        # 位置优先 + 并列按块 id 升序
        tie_hits = service.keyword_search(f"tie_{token}", limit=5)
        assert [(h.document_id, h.chunk_index) for h in tie_hits] == [
            (doc_1, 3),
            (doc_2, 0),
            (doc_1, 2),
        ]

        # 分类筛选
        cat_hits = service.keyword_search(f"tie_{token}", category_id=cat_b, limit=5)
        assert len(cat_hits) == 1 and cat_hits[0].document_id == doc_2
        assert mock_e.calls[-1] == (f"tie_{token}", "keyword", 1, cat_b)

        # 语义并列按块 id 升序（使用相同基向量 axis=10）
        monkeypatch.setattr(embeddings, "embed_query", lambda _: _basis_vector(10))
        sem_ties = service.semantic_search("same_vec", category_id=cat_a, limit=5)
        assert [(h.document_id, h.chunk_index) for h in sem_ties[:3]] == [
            (doc_1, 0),
            (doc_1, 2),
            (doc_1, 3),
        ]
        assert all(h.similarity == pytest.approx(1.0) for h in sem_ties[:3])

        # 不存在的正分类 ID：返回 [] 且历史记录 category_id=None
        missing_cat_hits = service.keyword_search(f"tie_{token}", category_id=999_999_999, limit=5)
        assert missing_cat_hits == []
        assert mock_e.calls[-1] == (f"tie_{token}", "keyword", 0, None)

        # 无命中也记录历史
        zero_hits = service.keyword_search(f"no_such_text_{token}", limit=5)
        assert zero_hits == []
        assert mock_e.calls[-1] == (f"no_such_text_{token}", "keyword", 0, None)

        # 历史接口抛错时结果照常返回
        monkeypatch.setattr(history, "record_search", lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("boom")))
        resilient = service.keyword_search(f"tie_{token}", category_id=cat_b, limit=5)
        assert len(resilient) == 1 and resilient[0].document_id == doc_2
    finally:
        with connect() as conn:
            require_test(conn)
            for did in (doc_1, doc_2):
                if did is not None:
                    conn.execute("DELETE FROM documents WHERE id = %s", (did,))
            for cid in (cat_a, cat_b):
                if cid is not None:
                    conn.execute("DELETE FROM categories WHERE id = %s", (cid,))
