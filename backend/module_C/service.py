from psycopg import Connection

from . import embeddings, parser, repository
from .schemas import Chunk


def prepare_chunks(file_bytes: bytes, filename: str) -> list[Chunk]:
    pages = parser.parse_pages(file_bytes, filename)
    encoded = embeddings.encode_pages(pages)
    if not encoded:
        raise ValueError("文档没有有效分块")
    return [Chunk(i, part.page_no, part.content, vector)
            for i, (part, vector) in enumerate(encoded)]


def insert_chunks(conn: Connection, document_id: int, chunks: list[Chunk]) -> int:
    return repository.insert_chunks(conn, document_id, chunks)
