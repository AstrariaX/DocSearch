"""F 的隔离验收。--db 用真实 PostgreSQL，--formal 另需完整业务和真实模型。"""
import os
import socket
import threading
import time
from uuid import uuid4

import psycopg
import pytest
import uvicorn

from backend.db.connection import connect, require_test
from backend.main import app
from frontend import api_client

pytestmark = pytest.mark.db


@pytest.fixture
def conn():
    # HTTP 请求另开连接，需要同时保证服务进程走测试配置。
    if os.getenv("DOCSEARCH_TEST") != "1":
        pytest.fail("请通过项目根目录的 pytest 在测试库中运行")
    with connect(test=True) as db:
        require_test(db)
        yield db


@pytest.fixture
def api(conn, monkeypatch):
    """在临时回环端口运行真实应用，避免误用已启动的演示或生产服务。"""
    server = uvicorn.Server(uvicorn.Config(
        app, access_log=False, log_config=None, ws="none", lifespan="off"
    ))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        monkeypatch.setenv("DOCSEARCH_API_URL", f"http://127.0.0.1:{port}")
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            deadline = time.monotonic() + 10
            while worker.is_alive() and not server.started and time.monotonic() < deadline:
                time.sleep(0.02)
            assert server.started, "测试 HTTP 服务未能启动"
            yield api_client.request
        finally:
            server.should_exit = True
            worker.join(timeout=10)
            assert not worker.is_alive(), "测试 HTTP 服务未能退出"


def test_frontend_sees_committed_category_only(conn, api):
    """同一名称在事务提交前不可见，提交后可读，删除后消失。"""
    assert api("GET", "health")["mock"] is False
    name = "F-" + uuid4().hex
    with conn.transaction():
        category = conn.execute(
            "INSERT INTO categories(name) VALUES (%s) RETURNING id", (name,)
        ).fetchone()[0]
        item = {"id": category, "name": name}
        assert item not in api("GET", "categories")
    try:
        assert item in api("GET", "categories")
    finally:
        with conn.transaction():
            conn.execute("DELETE FROM categories WHERE id=%s AND name=%s", (category, name))
    assert item not in api("GET", "categories")


def test_rejected_search_leaves_no_history(conn, api):
    key = uuid4().hex
    with pytest.raises(api_client.ApiError) as error:
        api("POST", "search/keyword", json={"query": key, "limit": 0})
    assert error.value.status == 422
    assert not conn.execute("SELECT 1 FROM search_history WHERE query=%s", (key,)).fetchone()


def test_duplicate_content_rolls_back_document_and_tag(conn):
    """真实 SHA-256 唯一冲突发生在关联写入后，整笔事务必须撤销。"""
    key = uuid4().hex
    insert = "INSERT INTO documents(filename,title,file_bytes) VALUES (%s,%s,%s) RETURNING id"
    with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction(force_rollback=True):
        doc = conn.execute(insert, ("first.txt", key, key.encode())).fetchone()[0]
        tag = conn.execute("INSERT INTO tags(name) VALUES (%s) RETURNING id", (key,)).fetchone()[0]
        conn.execute("INSERT INTO document_tags VALUES (%s,%s)", (doc, tag))
        conn.execute(insert, ("renamed.txt", key, key.encode()))
    assert not conn.execute("SELECT 1 FROM documents WHERE id=%s", (doc,)).fetchone()
    assert not conn.execute("SELECT 1 FROM tags WHERE id=%s", (tag,)).fetchone()
    assert not conn.execute("SELECT 1 FROM document_tags WHERE document_id=%s", (doc,)).fetchone()


def test_shared_tag_survives_deleting_one_document(conn):
    """联合主键允许两篇文档共享标签，只拒绝相同的关联对。"""
    key = uuid4().hex
    with conn.transaction(force_rollback=True):
        tag = conn.execute("INSERT INTO tags(name) VALUES (%s) RETURNING id", (key,)).fetchone()[0]
        first, second = conn.execute(
            """INSERT INTO documents(filename,title,file_bytes)
               VALUES ('a.txt','A',%s), ('b.txt','B',%s) RETURNING id""",
            ((key + "a").encode(), (key + "b").encode())
        ).fetchall()
        link = "INSERT INTO document_tags(document_id,tag_id) VALUES (%s,%s)"
        for doc in (first, second):
            conn.execute(link, (doc[0], tag))
        with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction():
            conn.execute(link, (first[0], tag))
        conn.execute("DELETE FROM documents WHERE id=%s", first)
        assert conn.execute(
            "SELECT document_id FROM document_tags WHERE tag_id=%s", (tag,)
        ).fetchall() == [second]


def test_category_delete_preserves_documents_and_history(conn):
    key = uuid4().hex
    with conn.transaction(force_rollback=True):
        category = conn.execute(
            "INSERT INTO categories(name) VALUES (%s) RETURNING id", (key,)
        ).fetchone()[0]
        doc = conn.execute(
            """INSERT INTO documents(filename,title,file_bytes,category_id)
               VALUES ('keep.txt',%s,%s,%s) RETURNING id""", (key, key.encode(), category)
        ).fetchone()[0]
        event = conn.execute(
            """INSERT INTO search_history(query,mode,category_id,result_count)
               VALUES (%s,'keyword',%s,1) RETURNING id""", (key, category)
        ).fetchone()[0]
        conn.execute("DELETE FROM categories WHERE id=%s", (category,))
        assert conn.execute("SELECT category_id FROM documents WHERE id=%s", (doc,)).fetchone() == (None,)
        assert conn.execute(
            "SELECT category_id FROM search_history WHERE id=%s", (event,)
        ).fetchone() == (None,)
        with pytest.raises(psycopg.errors.ForeignKeyViolation), conn.transaction():
            conn.execute("UPDATE documents SET category_id=%s WHERE id=%s", (category, doc))


@pytest.mark.formal
def test_real_upload_search_statistics_and_delete(conn, api):
    """用真实客户端和两种检索验收多标签计数、零命中历史与级联删除。"""
    if conn.info.dbname != "docsearch_accept_test":
        pytest.fail("请在未加载 seed 的 docsearch_accept_test 上执行正式验收")
    key = uuid4().hex
    content = ("数据库事务的原子性 " + key).encode()
    tags = [key + "-a", key + "-b"]
    before = api("GET", "statistics")
    try:
        category = api("POST", "categories", json={"name": key})["id"]
        a, b = [api("POST", "tags", json={"name": name})["id"] for name in tags]
        doc = api_client.upload(content, "atomic.txt", key, category, (b, a, b))["id"]
        metadata = api("GET", f"documents/{doc}")
        assert metadata["tag_ids"] == sorted([a, b]) and metadata["category_id"] == category
        for mode in ("keyword", "semantic"):
            hits = api("POST", f"search/{mode}", json={"query": key, "category_id": category, "limit": 1})
            assert [hit["document_id"] for hit in hits] == [doc]
            assert (hits[0]["similarity"] is None) == (mode == "keyword")
        miss = key + "-miss"
        assert api("POST", "search/keyword", json={"query": miss, "category_id": category}) == []
        events = api("GET", "history")["items"]
        assert sorted((e["mode"], e["result_count"]) for e in events if e["category_id"] == category) == [
            ("keyword", 0), ("keyword", 1), ("semantic", 1)
        ]
        after = api("GET", "statistics")
        assert after["searches"] == before["searches"] + 3
        assert after["documents"] == before["documents"] + 1
        assert after["by_category"][key] == 1
        assert all(after["by_tag"][name] == 1 for name in tags)

        api("DELETE", f"documents/{doc}")
        with pytest.raises(api_client.ApiError) as error:
            api("GET", f"documents/{doc}")
        assert error.value.status == 404
        assert not conn.execute("SELECT 1 FROM document_chunks WHERE document_id=%s", (doc,)).fetchone()
        assert not conn.execute("SELECT 1 FROM document_tags WHERE document_id=%s", (doc,)).fetchone()
        assert api("GET", "statistics")["by_category"][key] == 0
    finally:
        # 独立请求已各自提交。即使某一步失败，也只移除本次 UUID 对应的数据。
        conn.rollback()
        with conn.transaction():
            conn.execute("DELETE FROM search_history WHERE query IN (%s,%s)", (key, key + "-miss"))
            conn.execute("DELETE FROM documents WHERE sha256=sha256(%s)", (content,))
            conn.execute("DELETE FROM tags WHERE name IN (%s,%s)", tuple(tags))
            conn.execute("DELETE FROM categories WHERE name=%s", (key,))
