"""集成验收仅在不含固定向量的独立验收库执行。"""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.config import ROOT
from backend.db.connection import connect, require_test
from backend.main import app

pytestmark = pytest.mark.formal


def test_pdf_http_roundtrip():
    name = "PDF-" + uuid4().hex
    with connect(test=True) as conn:
        require_test(conn)
        assert conn.info.dbname == "docsearch_accept_test"
        assert not conn.execute("SELECT 1 FROM documents LIMIT 1").fetchone(), "验收须使用空文档库"
    client = TestClient(app)
    category = client.post("/api/categories", json={"name": name}).json()["data"]["id"]
    document_id = None
    query = "Cosine"
    try:
        assert client.put(f"/api/categories/{category}", json={"name": name + "-2"}).status_code == 200
        body = (ROOT / "fixtures/index.pdf").read_bytes()
        files = {"file": ("index.pdf", body, "application/pdf")}
        metadata = {"title": name, "category_id": category}
        response = client.post("/api/documents", files=files, data=metadata)
        assert response.status_code == 201, response.text
        document_id = response.json()["data"]["id"]
        assert client.post("/api/documents", files=files, data=metadata).status_code == 400
        with connect(test=True) as conn:
            rows = conn.execute("""SELECT page_no, vector_dims(embedding) FROM document_chunks
                WHERE document_id=%s ORDER BY chunk_index""", (document_id,)).fetchall()
            assert rows == [(1, 512), (2, 512)]
        for mode in ("keyword", "semantic"):
            result = client.post("/api/search/" + mode, json={
                "query": query, "category_id": category, "limit": 2
            }).json()["data"]
            assert any(hit["document_id"] == document_id and hit["page_no"] == 2
                       and query in hit["content"] for hit in result)
        path = f"/api/documents/{document_id}"
        assert client.put(path, json={"title": name + "-edited"}).status_code == 200
        detail = client.get(path).json()["data"]
        assert detail["title"] == name + "-edited" and detail["category_id"] is None
        assert client.get("/api/documents").json()["data"]["total"] == 1
        assert client.delete(path).status_code == 200
        assert client.get(path).status_code == 404
    finally:
        with connect(test=True) as conn:
            require_test(conn)
            conn.execute("DELETE FROM search_history WHERE query=%s AND category_id=%s", (query, category))
            if document_id is not None:
                conn.execute("DELETE FROM documents WHERE id=%s", (document_id,))
            conn.execute("DELETE FROM categories WHERE id=%s", (category,))
