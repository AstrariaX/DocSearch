"""使用独立验收库显式启用，保留失败，不自动退回模拟。"""
from uuid import uuid4
import pytest
from contracts import Chunk, Hit, Dashboard, Document
from backend.db.connection import connect, vector_param
from backend.module_B import service as b
from backend.module_C import service as c, embeddings
from backend.module_D import service as d
from backend.module_E import statistics
from module_F import generate_data

pytestmark = pytest.mark.formal


def test_real_embedding():
    vector_param(embeddings.embed_query("事务"))
    chunks = c.prepare_chunks("数据库事务".encode(), "sample.txt")
    assert chunks and all(isinstance(x, Chunk) and x.page_no is None for x in chunks)
    for x in chunks:
        vector_param(x.embedding)


def test_full_chain():
    key = uuid4().hex
    text = "检验事务的原子性 " + key
    before = statistics.get_dashboard_statistics()
    assert isinstance(before, Dashboard)
    category = b.create_category(key)
    doc = None
    try:
        doc = b.upload_document(text.encode(), "atomic.txt", key, category)
        assert any(isinstance(row, Document) and row.id == doc for row in b.list_documents())
        for fn, query in [(d.keyword_search, key), (d.semantic_search, "原子性")]:
            hits = fn(query, category, 1)
            assert len(hits) == 1 and isinstance(hits[0], Hit) and hits[0].document_id == doc
            assert (hits[0].similarity is None) == (fn is d.keyword_search)
        after = statistics.get_dashboard_statistics()
        assert after.documents == before.documents + 1 and after.searches == before.searches + 2
    finally:
        if doc is not None:
            b.delete_document(doc)
        b.delete_category(category)
    with connect() as conn:
        assert not conn.execute("SELECT 1 FROM document_chunks WHERE document_id=%s", (doc,)).fetchone()


def test_f_generator():
    with connect() as conn, conn.transaction(force_rollback=True):
        assert generate_data.generate_data(conn, 3) == 3
