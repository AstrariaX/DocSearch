from uuid import uuid4

import psycopg
import pytest

from backend.db.connection import connect, require_test
from backend.config import MODEL_DIR
from backend.module_C.service import insert_chunks, prepare_chunks
from contracts import Chunk, DIM


def test_invalid_chunks():
    for chunks in ([], [Chunk(1, None, "乱序", [])], [Chunk(0, 0, "页码", [])],
                   [Chunk(0, None, " ", [])]):
        with pytest.raises(ValueError):
            insert_chunks(None, 1, chunks)


@pytest.mark.db
def test_batch_and_caller_rollback():
    # 固定基向量只检验 SQL 参数和事务，模型效果在独立推理用例中验证。
    chunks = [Chunk(i, i + 1, text, [0.0] * i + [1.0] + [0.0] * (DIM - i - 1))
              for i, text in enumerate(["包含 ' 引号和 %s", "第二页"])]
    with connect(test=True) as conn:
        require_test(conn)
        with conn.transaction(force_rollback=True):
            doc_id = conn.execute(
                """INSERT INTO documents(filename, title, file_bytes)
                   VALUES (%s, %s, %s) RETURNING id""",
                ("temp.pdf", "C 回滚测试", uuid4().bytes),
            ).fetchone()[0]
            assert insert_chunks(conn, doc_id, chunks) == 2
            rows = conn.execute(
                """SELECT chunk_index, page_no, content, vector_dims(embedding), vector_norm(embedding)
                   FROM document_chunks WHERE document_id = %s ORDER BY chunk_index""",
                (doc_id,),
            ).fetchall()
            assert rows == [(c.chunk_index, c.page_no, c.content, DIM, 1.0) for c in chunks]
            with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction():
                insert_chunks(conn, doc_id, chunks)
        assert not conn.execute("SELECT 1 FROM documents WHERE id = %s", (doc_id,)).fetchone()
        assert not conn.execute("SELECT 1 FROM document_chunks WHERE document_id = %s",
                                (doc_id,)).fetchone()


@pytest.mark.db
def test_real_vectors_rollback_on_error():
    if not (MODEL_DIR / "model.safetensors").is_file():
        pytest.skip("需先运行 python -m scripts.model")
    raw = ("事务" * 300 + uuid4().hex).encode()
    chunks = prepare_chunks(raw, "c.txt")
    assert len(chunks) >= 2
    with pytest.raises(psycopg.errors.UniqueViolation):
        with connect(test=True) as conn:
            require_test(conn)
            doc_id = conn.execute(
                "INSERT INTO documents(filename, title, file_bytes) VALUES (%s,%s,%s) RETURNING id",
                ("c.txt", "C 写入异常", raw),
            ).fetchone()[0]
            assert insert_chunks(conn, doc_id, chunks) == len(chunks)
            insert_chunks(conn, doc_id, chunks)
    with connect(test=True) as conn:
        require_test(conn)
        assert not conn.execute("SELECT 1 FROM documents WHERE id=%s", (doc_id,)).fetchone()
        assert not conn.execute("SELECT 1 FROM document_chunks WHERE document_id=%s",
                                (doc_id,)).fetchone()
