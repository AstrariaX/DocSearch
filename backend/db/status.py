from backend.db.connection import connect


def extension_version() -> str | None:
    with connect() as conn:
        row = conn.execute("SELECT extversion FROM pg_extension WHERE extname=%s", ("vector",)).fetchone()
        return row[0] if row else None
