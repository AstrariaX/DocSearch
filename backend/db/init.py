"""python -m backend.db.init [--check] [--test] [--seed]"""
import argparse
import psycopg
from psycopg import sql
from backend.config import ROOT, settings
from backend.db.connection import connect, require_test


def init_test() -> None:
    target = settings(True)["dbname"]
    with psycopg.connect(**settings(), autocommit=True, connect_timeout=5) as admin:
        if not admin.execute("SELECT 1 FROM pg_database WHERE datname=%s", (target,)).fetchone():
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(target)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="只读检查")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--seed", action="store_true")
    args = parser.parse_args()
    if args.seed and (not args.test or args.check):
        parser.error("样本仅支持 --test --seed")
    if args.test and not args.check:
        init_test()
    with connect(test=args.test) as conn:
        if not args.check:
            conn.execute((ROOT / "backend/db/schema.sql").read_text(encoding="utf8"))
        if args.seed:
            require_test(conn)
            conn.execute("CREATE TEMP TABLE samples (filename text, body bytea) ON COMMIT DROP")
            for name in ("database.txt", "index.pdf"):
                conn.execute("INSERT INTO samples VALUES (%s,%s)",
                             (name, (ROOT / "fixtures" / name).read_bytes()))
            conn.execute((ROOT / "backend/db/seed.sql").read_text(encoding="utf8"))
        version = conn.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()
        tables = conn.execute("""SELECT count(*) FROM information_schema.tables
            WHERE table_schema='public' AND table_name IN
            ('categories','tags','documents','document_tags','document_chunks','search_history')""").fetchone()
        if not version or tables != (6,):
            raise RuntimeError("缺少 vector 扩展或项目表，请先初始化")
        print(conn.info.dbname, conn.info.server_version, "pgvector", version[0], "六张表就绪")


if __name__ == "__main__":
    main()
