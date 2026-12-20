"""Business rules and transaction boundaries for module B."""
from psycopg.errors import UniqueViolation

from backend.db.connection import connect
from backend.module_C import service as chunk_service
from contracts import Document, Label
from . import repository

MAX_FILE_BYTES = 20 * 1024 * 1024
RESERVED_CATEGORY_NAME = "未分类"


def _positive_id(value: int, field: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{field} 必须为正整数")
    return value


def _normalise_name(name: str, maximum: int, field: str) -> str:
    if not isinstance(name, str):
        raise ValueError(f"{field} 无效")
    normalized = name.strip()
    if not 1 <= len(normalized) <= maximum or not normalized.isprintable():
        raise ValueError(f"{field} 长度或字符无效")
    return normalized


def _normalise_category_id(category_id: int | None) -> int | None:
    if category_id is None:
        return None
    return _positive_id(category_id, "分类编号")


def _normalise_tag_ids(tag_ids: tuple[int, ...]) -> tuple[int, ...]:
    if not isinstance(tag_ids, tuple):
        raise ValueError("标签编号必须以 tuple 传入")
    return tuple(sorted({_positive_id(tag_id, "标签编号") for tag_id in tag_ids}))


def _normalise_filename(filename: str) -> str:
    if not isinstance(filename, str):
        raise ValueError("文件名无效")
    name = filename.replace("\\", "/").split("/")[-1].strip()
    stem, separator, suffix = name.rpartition(".")
    if (
        not separator
        or not stem.strip()
        or len(name) > 255
        or not name.isprintable()
        or suffix.lower() not in {"pdf", "txt"}
    ):
        raise ValueError("仅支持名称有效的 PDF 或 TXT 文件")
    return name


def _validate_upload(file_bytes: bytes, filename: str, title: str,
                     category_id: int | None,
                     tag_ids: tuple[int, ...]) -> tuple[str, str, int | None, tuple[int, ...]]:
    if type(file_bytes) is not bytes or not 1 <= len(file_bytes) <= MAX_FILE_BYTES:
        raise ValueError("文档须为 1 字节至 20 MiB")
    normalised_filename = _normalise_filename(filename)
    normalised_title = _normalise_name(title, 200, "标题")
    normalised_category_id = _normalise_category_id(category_id)
    normalised_tag_ids = _normalise_tag_ids(tag_ids)

    if normalised_filename.lower().endswith(".txt"):
        try:
            text = file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("TXT 须使用 UTF-8 编码") from exc
        if not text.strip():
            raise ValueError("TXT 文件没有可用文本")

    return (
        normalised_filename,
        normalised_title,
        normalised_category_id,
        normalised_tag_ids,
    )


def _create_label(name: str, table: str, maximum: int) -> int:
    normalized = _normalise_name(name, maximum, "名称")
    if table == "categories" and normalized == RESERVED_CATEGORY_NAME:
        raise ValueError("未分类为保留名称")
    with connect() as conn:
        return repository.create_label(conn, table, normalized)


def _rename_label(label_id: int, name: str, table: str, maximum: int) -> None:
    key = _positive_id(label_id, "字典编号")
    normalized = _normalise_name(name, maximum, "名称")
    if table == "categories" and normalized == RESERVED_CATEGORY_NAME:
        raise ValueError("未分类为保留名称")
    with connect() as conn:
        if not repository.rename_label(conn, table, key, normalized):
            raise LookupError("字典不存在")


def _delete_label(label_id: int, table: str) -> None:
    key = _positive_id(label_id, "字典编号")
    with connect() as conn:
        if not repository.delete_label(conn, table, key):
            raise LookupError("字典不存在")


def upload_document(file_bytes: bytes, filename: str, title: str,
                    category_id: int | None = None,
                    tag_ids: tuple[int, ...] = ()) -> int:
    filename, title, category_id, tag_ids = _validate_upload(
        file_bytes, filename, title, category_id, tag_ids
    )

    # C may parse and encode outside the database transaction. Its inserts below
    # use this service's transaction so a partial upload can never be committed.
    chunks = chunk_service.prepare_chunks(file_bytes, filename)
    if not chunks:
        raise ValueError("文档没有可用分块")

    try:
        with connect() as conn:
            document_id = repository.insert_document(
                conn, file_bytes, filename, title, category_id
            )
            repository.insert_document_tags(conn, document_id, tag_ids)
            inserted = chunk_service.insert_chunks(conn, document_id, chunks)
            if inserted != len(chunks):
                raise RuntimeError("分块写入数量与预期不一致")
            return document_id
    except UniqueViolation as exc:
        if exc.diag.constraint_name == "documents_sha256_key":
            raise ValueError("该文件内容已存在") from exc
        raise


def get_document(document_id: int) -> Document:
    key = _positive_id(document_id, "文档编号")
    with connect() as conn:
        document = repository.get_document(conn, key)
    if document is None:
        raise LookupError("文档不存在")
    return document


def list_documents() -> list[Document]:
    with connect() as conn:
        return repository.list_documents(conn)


def update_document(document_id: int, title: str, category_id: int | None,
                    tag_ids: tuple[int, ...]) -> None:
    key = _positive_id(document_id, "文档编号")
    normalized_title = _normalise_name(title, 200, "标题")
    normalized_category_id = _normalise_category_id(category_id)
    normalized_tag_ids = _normalise_tag_ids(tag_ids)
    with connect() as conn:
        if not repository.update_document(
            conn, key, normalized_title, normalized_category_id, normalized_tag_ids
        ):
            raise LookupError("文档不存在")


def delete_document(document_id: int) -> None:
    key = _positive_id(document_id, "文档编号")
    with connect() as conn:
        if not repository.delete_document(conn, key):
            raise LookupError("文档不存在")


def list_categories() -> list[Label]:
    with connect() as conn:
        return repository.list_categories(conn)


def create_category(name: str) -> int:
    return _create_label(name, "categories", 80)


def rename_category(category_id: int, name: str) -> None:
    _rename_label(category_id, name, "categories", 80)


def delete_category(category_id: int) -> None:
    _delete_label(category_id, "categories")


def list_tags() -> list[Label]:
    with connect() as conn:
        return repository.list_tags(conn)


def create_tag(name: str) -> int:
    return _create_label(name, "tags", 40)


def rename_tag(tag_id: int, name: str) -> None:
    _rename_label(tag_id, name, "tags", 40)


def delete_tag(tag_id: int) -> None:
    _delete_label(tag_id, "tags")
