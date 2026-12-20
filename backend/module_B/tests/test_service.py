from uuid import uuid4

import pytest

from backend.db.connection import connect
from backend.module_B import service
from mocks import c


@pytest.fixture
def test_doubles(monkeypatch):
    monkeypatch.setattr(service.chunk_service, "prepare_chunks", c.prepare_chunks)
    monkeypatch.setattr(service.chunk_service, "insert_chunks", c.insert_chunks)


def test_document_tag_insert_uses_psycopg_cursor_executemany():
    calls = []

    class Cursor:
        def __enter__(self):
            return self

        def __exit__(self, error_type, error, traceback):
            return False

        def executemany(self, query, params):
            calls.append((query, list(params)))

    class Connection:
        def cursor(self):
            return Cursor()

    service.repository.insert_document_tags(Connection(), 41, (3, 8))
    assert calls == [
        (
            "INSERT INTO document_tags (document_id, tag_id) VALUES (%s, %s)",
            [(41, 3), (41, 8)],
        )
    ]


def _file_bytes() -> bytes:
    return f"B 测试文档 {uuid4()}".encode("utf-8")


def _delete_document_if_present(document_id: int) -> None:
    try:
        service.delete_document(document_id)
    except LookupError:
        pass


def test_upload_prepares_chunks_before_one_shared_transaction(monkeypatch):
    events = []
    connection = object()

    class Transaction:
        def __enter__(self):
            events.append("begin")
            return connection

        def __exit__(self, error_type, error, traceback):
            events.append("rollback" if error_type else "commit")
            return False

    def prepare(file_bytes, filename):
        events.append(("prepare", filename))
        return ["chunk"]

    def insert_document(conn, file_bytes, filename, title, category_id):
        assert conn is connection
        events.append(("document", filename, title, category_id))
        return 91

    def insert_tags(conn, document_id, tag_ids):
        assert conn is connection
        events.append(("tags", document_id, tag_ids))

    def insert_chunks(conn, document_id, chunks):
        assert conn is connection
        events.append(("chunks", document_id, chunks))
        return 1

    monkeypatch.setattr(service, "connect", lambda: Transaction())
    monkeypatch.setattr(service.chunk_service, "prepare_chunks", prepare)
    monkeypatch.setattr(service.chunk_service, "insert_chunks", insert_chunks)
    monkeypatch.setattr(service.repository, "insert_document", insert_document)
    monkeypatch.setattr(service.repository, "insert_document_tags", insert_tags)

    result = service.upload_document(
        "事务文本".encode("utf-8"), r"C:\incoming\document.TXT", " 标题 ", 7, (9, 2, 9)
    )
    assert result == 91
    assert events == [
        ("prepare", "document.TXT"),
        "begin",
        ("document", "document.TXT", "标题", 7),
        ("tags", 91, (2, 9)),
        ("chunks", 91, ["chunk"]),
        "commit",
    ]


@pytest.mark.db
def test_upload_detail_and_list_document(test_doubles):
    category_name = f"B分类{uuid4().hex}"
    tag_names = (f"B标签甲{uuid4().hex}", f"B标签乙{uuid4().hex}")
    category_id = service.create_category(category_name)
    tag_ids = tuple(service.create_tag(name) for name in tag_names)
    file_bytes = _file_bytes()
    document_id = None
    try:
        document_id = service.upload_document(
            file_bytes, r"C:\incoming\sample.TXT", "  B 事务样例  ", category_id,
            tuple(reversed(tag_ids)),
        )
        detail = service.get_document(document_id)
        assert detail.filename == "sample.TXT"
        assert detail.title == "B 事务样例"
        assert detail.category_id == category_id
        assert detail.tag_ids == tuple(sorted(tag_ids))
        assert service.list_documents()[0] == detail
    finally:
        if document_id is not None:
            _delete_document_if_present(document_id)
        for tag_id in tag_ids:
            service.delete_tag(tag_id)
        service.delete_category(category_id)


@pytest.mark.db
def test_upload_rolls_back_document_links_and_partial_chunks(monkeypatch):
    monkeypatch.setattr(service.chunk_service, "prepare_chunks", c.prepare_chunks)

    def insert_then_fail(conn, document_id, chunks):
        assert c.insert_chunks(conn, document_id, chunks) == 1
        raise RuntimeError("模拟分块写入中断")

    monkeypatch.setattr(service.chunk_service, "insert_chunks", insert_then_fail)
    file_bytes = _file_bytes()
    category_id = service.create_category(f"B回滚分类{uuid4().hex}")
    tag_id = service.create_tag(f"B回滚标签{uuid4().hex}")
    try:
        with pytest.raises(RuntimeError, match="模拟分块写入中断"):
            service.upload_document(
                file_bytes, "rollback.txt", "回滚事务", category_id, (tag_id,)
            )

        with connect() as conn:
            assert conn.execute(
                "SELECT 1 FROM documents WHERE file_bytes = %s", (file_bytes,)
            ).fetchone() is None
            assert conn.execute(
                """SELECT 1 FROM document_tags AS dt
                   JOIN documents AS d ON d.id = dt.document_id
                   WHERE d.file_bytes = %s""",
                (file_bytes,),
            ).fetchone() is None
    finally:
        service.delete_tag(tag_id)
        service.delete_category(category_id)


@pytest.mark.db
def test_duplicate_content_is_rejected(test_doubles):
    file_bytes = _file_bytes()
    document_id = service.upload_document(file_bytes, "duplicate.txt", "首次上传")
    try:
        with pytest.raises(ValueError, match="内容已存在"):
            service.upload_document(file_bytes, "duplicate-again.txt", "重复上传")
    finally:
        _delete_document_if_present(document_id)


@pytest.mark.db
def test_update_replaces_associations_and_category_delete_sets_null(test_doubles):
    first_category = service.create_category(f"B分类旧{uuid4().hex}")
    second_category = service.create_category(f"B分类新{uuid4().hex}")
    first_tag = service.create_tag(f"B标签旧{uuid4().hex}")
    second_tag = service.create_tag(f"B标签新{uuid4().hex}")
    document_id = None
    try:
        document_id = service.upload_document(
            _file_bytes(), "update.txt", "更新前", first_category, (first_tag,)
        )
        service.update_document(document_id, " 更新后 ", second_category, (second_tag, second_tag))
        updated = service.get_document(document_id)
        assert (updated.title, updated.category_id, updated.tag_ids) == (
            "更新后", second_category, (second_tag,)
        )

        service.update_document(document_id, "清空关联", None, ())
        cleared = service.get_document(document_id)
        assert cleared.category_id is None
        assert cleared.tag_ids == ()

        service.update_document(document_id, "待分类删除", first_category, (first_tag,))
        service.delete_category(first_category)
        assert service.get_document(document_id).category_id is None
    finally:
        if document_id is not None:
            _delete_document_if_present(document_id)
        service.delete_tag(first_tag)
        service.delete_tag(second_tag)
        service.delete_category(second_category)


@pytest.mark.db
def test_document_delete_cascades_chunks_and_tag_links(test_doubles):
    tag_id = service.create_tag(f"B级联标签{uuid4().hex}")
    file_bytes = _file_bytes()
    document_id = service.upload_document(file_bytes, "cascade.txt", "级联删除", tag_ids=(tag_id,))
    service.delete_document(document_id)
    with connect() as conn:
        assert conn.execute(
            "SELECT 1 FROM documents WHERE id = %s", (document_id,)
        ).fetchone() is None
        assert conn.execute(
            "SELECT 1 FROM document_chunks WHERE document_id = %s", (document_id,)
        ).fetchone() is None
        assert conn.execute(
            "SELECT 1 FROM document_tags WHERE document_id = %s", (document_id,)
        ).fetchone() is None
    service.delete_tag(tag_id)


@pytest.mark.parametrize(
    "file_bytes,filename,title",
    [
        (b"", "empty.txt", "标题"),
        (b"x" * (20 * 1024 * 1024 + 1), "large.txt", "标题"),
        (b"\xff", "encoding.txt", "标题"),
        ("内容".encode("utf-8"), "no-extension", "标题"),
        ("内容".encode("utf-8"), ".txt", "标题"),
        ("内容".encode("utf-8"), "file.txt", "  "),
    ],
    ids=["empty", "too-large", "invalid-encoding", "missing-extension", "empty-stem", "blank-title"],
)
def test_invalid_upload_is_rejected_before_chunking(file_bytes, filename, title, monkeypatch):
    def unexpected(*args):
        raise AssertionError("无效上传不应调用解析")

    monkeypatch.setattr(service.chunk_service, "prepare_chunks", unexpected)
    with pytest.raises(ValueError):
        service.upload_document(file_bytes, filename, title)


@pytest.mark.db
def test_label_crud_and_reserved_category_name():
    category_name = f"B分类CRUD{uuid4().hex}"
    tag_name = f"B标签CRUD{uuid4().hex}"
    category_id = service.create_category(category_name)
    tag_id = service.create_tag(tag_name)
    try:
        assert any(item.id == category_id for item in service.list_categories())
        assert any(item.id == tag_id for item in service.list_tags())
        service.rename_category(category_id, category_name + "改")
        service.rename_tag(tag_id, tag_name + "改")
        assert next(item.name for item in service.list_categories() if item.id == category_id) == category_name + "改"
        assert next(item.name for item in service.list_tags() if item.id == tag_id) == tag_name + "改"
        with pytest.raises(ValueError, match="保留名称"):
            service.create_category("未分类")
    finally:
        service.delete_category(category_id)
        service.delete_tag(tag_id)


@pytest.mark.db
def test_missing_document_raises_lookup_error():
    with pytest.raises(LookupError, match="文档不存在"):
        service.get_document(2**62)
