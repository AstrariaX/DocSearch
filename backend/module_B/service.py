from backend.db.connection import connect
from . import repository
from contracts import PendingModule, Document, Label


def upload_document(file_bytes: bytes, filename: str, title: str, category_id: int | None = None, tag_ids: tuple[int, ...] = ()) -> int:
    raise PendingModule("backend.module_B.service.upload_document 尚待 B 实现")


def get_document(document_id: int) -> Document:
    raise PendingModule("待 B 实现详情")


def list_documents() -> list[Document]:
    raise PendingModule("backend.module_B.service.list_documents 尚待 B 实现")


def update_document(document_id: int, title: str, category_id: int | None, tag_ids: tuple[int, ...]) -> None:
    raise PendingModule("backend.module_B.service.update_document 尚待 B 实现")


def delete_document(document_id: int) -> None:
    raise PendingModule("backend.module_B.service.delete_document 尚待 B 实现")


def list_categories() -> list[Label]:
    with connect() as conn:
        return repository.list_categories(conn)


def create_category(name: str) -> int:
    raise PendingModule("backend.module_B.service.create_category 尚待 B 实现")


def rename_category(category_id: int, name: str) -> None:
    raise PendingModule("backend.module_B.service.rename_category 尚待 B 实现")


def delete_category(category_id: int) -> None:
    raise PendingModule("backend.module_B.service.delete_category 尚待 B 实现")


def list_tags() -> list[Label]:
    raise PendingModule("backend.module_B.service.list_tags 尚待 B 实现")


def create_tag(name: str) -> int:
    raise PendingModule("backend.module_B.service.create_tag 尚待 B 实现")


def rename_tag(tag_id: int, name: str) -> None:
    raise PendingModule("backend.module_B.service.rename_tag 尚待 B 实现")


def delete_tag(tag_id: int) -> None:
    raise PendingModule("backend.module_B.service.delete_tag 尚待 B 实现")
