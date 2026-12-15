from psycopg import Connection
from . import repository
from contracts import PendingModule, Chunk


def prepare_chunks(file_bytes: bytes, filename: str) -> list[Chunk]:
    raise PendingModule("backend.module_C.service.prepare_chunks 尚待 C 实现")


def insert_chunks(conn: Connection, document_id: int, chunks: list[Chunk]) -> int:
    return repository.insert_chunks(conn, document_id, chunks)
