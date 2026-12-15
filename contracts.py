"""公开类型和可检查的签名。业务代码从各 module_X 导入。"""
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from psycopg import Connection

BASE_VERSION = "2.0"
CONTRACT_VERSION = "2.0"
DIM = 512
Mode = Literal["keyword", "semantic"]


class PendingModule(NotImplementedError):
    """基础包保留的未实现入口。"""


class ModelError(RuntimeError):
    """模型不可用或推理失败。"""


@dataclass(frozen=True)
class Label:
    id: int
    name: str


@dataclass(frozen=True)
class Document:
    id: int
    filename: str
    title: str
    category_id: int | None
    tag_ids: tuple[int, ...]
    created_at: datetime


@dataclass(frozen=True)
class Chunk:
    chunk_index: int
    page_no: int | None
    content: str
    embedding: list[float]


@dataclass(frozen=True)
class Hit:
    document_id: int
    filename: str
    title: str
    chunk_index: int
    page_no: int | None
    content: str
    similarity: float | None


@dataclass(frozen=True)
class Dashboard:
    documents: int
    searches: int
    by_category: dict[str, int]
    by_tag: dict[str, int]
    by_mode: dict[Mode, int]


@dataclass(frozen=True)
class Trial:
    indexed: bool
    rows: int
    execution_ms: float
    plan: str


@dataclass(frozen=True)
class Comparison:
    query: str
    keyword_ids: list[int]
    semantic_ids: list[int]


class module_B_service(Protocol):
    """backend.module_B.service"""
    @staticmethod
    def upload_document(file_bytes: bytes, filename: str, title: str, category_id: int | None = None, tag_ids: tuple[int, ...] = ()) -> int: ...

    @staticmethod
    def get_document(document_id: int) -> Document: ...

    @staticmethod
    def list_documents() -> list[Document]: ...

    @staticmethod
    def update_document(document_id: int, title: str, category_id: int | None, tag_ids: tuple[int, ...]) -> None: ...

    @staticmethod
    def delete_document(document_id: int) -> None: ...

    @staticmethod
    def list_categories() -> list[Label]: ...

    @staticmethod
    def create_category(name: str) -> int: ...

    @staticmethod
    def rename_category(category_id: int, name: str) -> None: ...

    @staticmethod
    def delete_category(category_id: int) -> None: ...

    @staticmethod
    def list_tags() -> list[Label]: ...

    @staticmethod
    def create_tag(name: str) -> int: ...

    @staticmethod
    def rename_tag(tag_id: int, name: str) -> None: ...

    @staticmethod
    def delete_tag(tag_id: int) -> None: ...


class module_C_service(Protocol):
    """backend.module_C.service"""
    @staticmethod
    def prepare_chunks(file_bytes: bytes, filename: str) -> list[Chunk]: ...

    @staticmethod
    def insert_chunks(conn: Connection, document_id: int, chunks: list[Chunk]) -> int: ...


class module_C_embeddings(Protocol):
    """backend.module_C.embeddings"""
    @staticmethod
    def embed_query(text: str) -> list[float]: ...


class module_D_service(Protocol):
    """backend.module_D.service"""
    @staticmethod
    def keyword_search(query: str, category_id: int | None = None, limit: int = 5) -> list[Hit]: ...

    @staticmethod
    def semantic_search(query: str, category_id: int | None = None, limit: int = 5) -> list[Hit]: ...


class module_E_history(Protocol):
    """backend.module_E.history"""
    @staticmethod
    def record_search(query: str, mode: Mode, result_count: int, category_id: int | None = None) -> bool: ...


class module_E_statistics(Protocol):
    """backend.module_E.statistics"""
    @staticmethod
    def get_dashboard_statistics() -> Dashboard: ...


class module_F_generate_data(Protocol):
    """module_F.generate_data"""
    @staticmethod
    def generate_data(conn: Connection, count: int, seed: int = 42) -> int: ...


class module_F_benchmark(Protocol):
    """module_F.benchmark"""
    @staticmethod
    def benchmark(conn: Connection) -> list[Trial]: ...


class module_F_evaluate_search(Protocol):
    """module_F.evaluate_search"""
    @staticmethod
    def evaluate_search(queries: list[str]) -> list[Comparison]: ...


class module_B_page(Protocol):
    """frontend.views.documents"""
    @staticmethod
    def render() -> None: ...


class module_D_page(Protocol):
    """frontend.views.search"""
    @staticmethod
    def render() -> None: ...


class module_E_page(Protocol):
    """frontend.views.dashboard"""
    @staticmethod
    def render() -> None: ...
