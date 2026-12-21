"""Parametrized persistence operations for documents and their labels."""
from psycopg import Connection, sql

from contracts import Document, Label


def list_categories(conn: Connection) -> list[Label]:
    rows = conn.execute("SELECT id, name FROM categories ORDER BY id")
    return [Label(int(row[0]), row[1]) for row in rows]


def list_tags(conn: Connection) -> list[Label]:
    rows = conn.execute("SELECT id, name FROM tags ORDER BY id")
    return [Label(int(row[0]), row[1]) for row in rows]


def insert_document(conn: Connection, file_bytes: bytes, filename: str,
                    title: str, category_id: int | None) -> int:
    row = conn.execute(
        """INSERT INTO documents (file_bytes, filename, title, category_id)
           VALUES (%s, %s, %s, %s) RETURNING id""",
        (file_bytes, filename, title, category_id),
    ).fetchone()
    return int(row[0])


def insert_document_tags(conn: Connection, document_id: int,
                         tag_ids: tuple[int, ...]) -> None:
    if tag_ids:
        with conn.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO document_tags (document_id, tag_id) VALUES (%s, %s)",
                ((document_id, tag_id) for tag_id in tag_ids),
            )


_DOCUMENT_SELECT = """SELECT d.id, d.filename, d.title, d.category_id,
       COALESCE(array_agg(dt.tag_id ORDER BY dt.tag_id)
                FILTER (WHERE dt.tag_id IS NOT NULL), ARRAY[]::bigint[]),
       d.created_at
       FROM documents AS d
       LEFT JOIN document_tags AS dt ON dt.document_id = d.id"""


def _document_from_row(row: tuple) -> Document:
    return Document(
        id=int(row[0]),
        filename=row[1],
        title=row[2],
        category_id=int(row[3]) if row[3] is not None else None,
        tag_ids=tuple(int(tag_id) for tag_id in row[4]),
        created_at=row[5],
    )


def get_document(conn: Connection, document_id: int) -> Document | None:
    row = conn.execute(
        _DOCUMENT_SELECT + " WHERE d.id = %s GROUP BY d.id",
        (document_id,),
    ).fetchone()
    return _document_from_row(row) if row is not None else None


def list_documents(conn: Connection) -> list[Document]:
    rows = conn.execute(_DOCUMENT_SELECT + " GROUP BY d.id ORDER BY d.id DESC")
    return [_document_from_row(row) for row in rows]


def update_document(conn: Connection, document_id: int, title: str,
                    category_id: int | None, tag_ids: tuple[int, ...]) -> bool:
    row = conn.execute(
        """UPDATE documents SET title = %s, category_id = %s
           WHERE id = %s RETURNING id""",
        (title, category_id, document_id),
    ).fetchone()
    if row is None:
        return False
    conn.execute("DELETE FROM document_tags WHERE document_id = %s", (document_id,))
    insert_document_tags(conn, document_id, tag_ids)
    return True


def delete_document(conn: Connection, document_id: int) -> bool:
    row = conn.execute(
        "DELETE FROM documents WHERE id = %s RETURNING id", (document_id,)
    ).fetchone()
    return row is not None


def _label_query(table: str, statement: str, conn: Connection,
                 *params: object) -> tuple | None:
    if table not in {"categories", "tags"}:
        raise ValueError("不支持的字典类型")
    row = conn.execute(
        sql.SQL(statement).format(sql.Identifier(table)), params
    ).fetchone()
    return row


def create_label(conn: Connection, table: str, name: str) -> int:
    row = _label_query(
        table, "INSERT INTO {} (name) VALUES (%s) RETURNING id", conn, name
    )
    return int(row[0])


def rename_label(conn: Connection, table: str, label_id: int, name: str) -> bool:
    row = _label_query(
        table,
        "UPDATE {} SET name = %s WHERE id = %s RETURNING id",
        conn,
        name,
        label_id,
    )
    return row is not None


def delete_label(conn: Connection, table: str, label_id: int) -> bool:
    row = _label_query(
        table, "DELETE FROM {} WHERE id = %s RETURNING id", conn, label_id
    )
    return row is not None
