from uuid import uuid4
import psycopg
import pytest
from backend.db.connection import connect, require_test, vector_param
from mocks import c

pytestmark = pytest.mark.db


def new_doc(conn):
    return conn.execute("""INSERT INTO documents(filename,title,file_bytes)
        VALUES ('demo.txt','回滚测试',%s) RETURNING id""", (uuid4().bytes,)).fetchone()[0]


def test_schema():
    with connect() as conn:
        require_test(conn)
        assert conn.execute("SELECT vector_dims(embedding) FROM document_chunks LIMIT 1").fetchone() == (512,)
        assert conn.execute("""SELECT count(*) FROM search_history
            WHERE query IN ('测试·事务','测试·向量')""").fetchone()[0] >= 2
        assert conn.execute("""SELECT count(*) FROM documents d JOIN document_tags t
            ON d.id=t.document_id WHERE d.filename='index.pdf'""").fetchone()[0] >= 2


@pytest.mark.mock
def test_distance():
    with connect() as conn:
        result = conn.execute("""SELECT d.filename, c.page_no, 1-(c.embedding <=> %s::vector) AS score
            FROM document_chunks c JOIN documents d ON c.document_id=d.id
            WHERE d.title IN ('测试·index.pdf','测试·database.txt') ORDER BY score DESC LIMIT 1""",
            (vector_param(c.embed_query("向量")),)).fetchone()
        assert result == ("index.pdf", 2, 1.0)


@pytest.mark.mock
def test_upload_rollback():
    with pytest.raises(RuntimeError, match="中断"):
        with connect() as conn:
            doc = new_doc(conn)
            assert c.insert_chunks(conn, doc, c.prepare_chunks(b"a", "a.txt")) == 1
            raise RuntimeError("中断")
    with connect() as conn:
        assert not conn.execute("SELECT 1 FROM documents WHERE id=%s", (doc,)).fetchone()
        assert not conn.execute("SELECT 1 FROM document_chunks WHERE document_id=%s", (doc,)).fetchone()


def test_constraints():
    with connect() as conn, conn.transaction(force_rollback=True):
        doc = new_doc(conn)
        tag = conn.execute("SELECT id FROM tags LIMIT 1").fetchone()[0]
        conn.execute("INSERT INTO document_tags VALUES (%s,%s)", (doc, tag))
        for error, query, args in [
            (psycopg.errors.UniqueViolation, "INSERT INTO document_tags VALUES (%s,%s)", (doc, tag)),
            (psycopg.errors.ForeignKeyViolation, "INSERT INTO document_tags VALUES (%s,%s)", (-1,tag)),
            (psycopg.errors.CheckViolation, "INSERT INTO tags(name) VALUES (%s)", (" ",)),
            (psycopg.errors.DataException, """INSERT INTO document_chunks
             (document_id, chunk_index, content, embedding) VALUES (%s,0,'x','[1,2]')""", (doc,)),
        ]:
            with pytest.raises(error), conn.transaction():
                conn.execute(query, args)
        conn.execute("DELETE FROM documents WHERE id=%s", (doc,))
        assert not conn.execute("SELECT 1 FROM document_tags WHERE document_id=%s", (doc,)).fetchone()
