"""E 仓储：检索历史与首页统计的参数化 SQL。"""
from datetime import timezone

from psycopg import Connection
from contracts import Dashboard, Mode
from .schemas import HistoryItem


def _utc(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def insert_history(conn: Connection, query: str, mode: Mode, result_count: int,
                   category_id: int | None) -> None:
    conn.execute(
        """INSERT INTO search_history(query, mode, result_count, category_id)
           VALUES (%s, %s, %s, %s)""",
        (query, mode, result_count, category_id),
    )


def history(conn: Connection) -> list[HistoryItem]:
    rows = conn.execute(
        """SELECT id, query, mode, category_id, result_count, searched_at
           FROM search_history
           ORDER BY searched_at DESC, id DESC"""
    )
    return [
        HistoryItem(
            id=row[0],
            query=row[1],
            mode=row[2],
            category_id=row[3],
            result_count=row[4],
            searched_at=_utc(row[5]),
        )
        for row in rows
    ]


def statistics(conn: Connection) -> Dashboard:
    documents = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    searches = conn.execute("SELECT COUNT(*) FROM search_history").fetchone()[0]

    by_category: dict[str, int] = {}
    for name, count in conn.execute(
        """SELECT c.name, COUNT(DISTINCT d.id)
           FROM categories AS c
           LEFT JOIN documents AS d ON d.category_id = c.id
           GROUP BY c.id, c.name
           ORDER BY c.id"""
    ):
        by_category[name] = count
    by_category["未分类"] = conn.execute(
        "SELECT COUNT(*) FROM documents WHERE category_id IS NULL"
    ).fetchone()[0]

    by_tag: dict[str, int] = {}
    for name, count in conn.execute(
        """SELECT t.name, COUNT(DISTINCT dt.document_id)
           FROM tags AS t
           LEFT JOIN document_tags AS dt ON dt.tag_id = t.id
           GROUP BY t.id, t.name
           ORDER BY t.id"""
    ):
        by_tag[name] = count

    by_mode: dict[Mode, int] = {"keyword": 0, "semantic": 0}
    for mode, count in conn.execute(
        "SELECT mode, COUNT(*) FROM search_history GROUP BY mode"
    ):
        if mode in by_mode:
            by_mode[mode] = count

    return Dashboard(
        documents=documents,
        searches=searches,
        by_category=by_category,
        by_tag=by_tag,
        by_mode=by_mode,
    )
