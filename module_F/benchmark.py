"""在隔离库中比较同一分类查询建 B-tree 前后的实际执行计划。"""

import argparse
import json
import os
from pathlib import Path

from psycopg import Connection
from psycopg.types.json import set_json_loads

from backend.db.connection import connect, require_test
from contracts import Trial
from module_F.generate_data import generate_data


_QUERY = "SELECT id, title FROM pg_temp.f_documents WHERE category_id = %s"
_EXPLAIN = "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + _QUERY
_REPEATS = 5


def _check_test(conn: Connection) -> None:
    require_test(conn)
    if os.getenv("DOCSEARCH_TEST") != "1":
        raise RuntimeError("性能实验要求 DOCSEARCH_TEST=1")


def _measure(conn: Connection) -> tuple[int, list[Trial]]:
    _check_test(conn)
    trials = []
    # 独立保存点确保临时表随本次实验撤销，可在同一外部事务中重复调用。
    with conn.transaction(force_rollback=True), conn.cursor() as cur:
        cur.execute("""
            CREATE TEMP TABLE f_documents ON COMMIT DROP AS
            SELECT id, title, category_id FROM documents ORDER BY id
        """)
        cur.execute("ALTER TABLE pg_temp.f_documents ADD PRIMARY KEY (id)")
        # 固定命中数最少的非空分类，并以 ID 打破并列。
        cur.execute("""
            SELECT category_id, count(*) FROM pg_temp.f_documents
            WHERE category_id IS NOT NULL
            GROUP BY category_id ORDER BY count(*), category_id LIMIT 1
        """)
        target = cur.fetchone()
        if target is None:
            raise ValueError("性能实验需要至少一篇有分类的文档")
        category_id, expected_rows = target

        # 只改变本游标的 JSON 解码方式，保留 PostgreSQL 返回的完整原文。
        set_json_loads(lambda data: bytes(data).decode("utf-8"), cur)
        for indexed in (False, True):
            if indexed:
                cur.execute("CREATE INDEX f_category ON pg_temp.f_documents USING btree (category_id)")
            cur.execute("ANALYZE pg_temp.f_documents")
            cur.execute(_EXPLAIN, (category_id,), prepare=False).fetchone()  # 预热
            for _ in range(_REPEATS):
                raw, = cur.execute(_EXPLAIN, (category_id,), prepare=False).fetchone()
                result = json.loads(raw)[0]
                rows = result["Plan"]["Actual Rows"]
                if rows != expected_rows:
                    raise RuntimeError("两组查询必须命中同一批记录，请核对实验数据")
                # PostgreSQL 18 的 JSON 计划可能将实际行数表示为 100.0。
                trials.append(Trial(indexed, int(rows), float(result["Execution Time"]), raw))
    return category_id, trials


def benchmark(conn: Connection) -> list[Trial]:
    """测量传入测试连接可见的文档。indexed 表示索引存在，实际扫描方式见 plan。"""
    return _measure(conn)[1]


def _main() -> None:
    from module_F.export import export_results

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count 必须为正整数")

    with connect(test=True) as conn, conn.transaction(force_rollback=True):
        _check_test(conn)
        if conn.info.dbname != "docsearch_perf_test":
            raise RuntimeError("请设置 TEST_DB_NAME=docsearch_perf_test 并用 --test 初始化")
        if conn.execute("SELECT EXISTS (SELECT 1 FROM documents)").fetchone()[0]:
            raise RuntimeError("性能库已有文档，请使用独立的空性能库，不要加载 seed")
        pg_version, = conn.execute("SHOW server_version").fetchone()
        count = generate_data(conn, args.count, args.seed)
        if count != args.count or conn.execute("SELECT count(*) FROM documents").fetchone()[0] != count:
            raise RuntimeError("实际文档规模与请求不一致")
        category_id, trials = _measure(conn)

    directory = Path(__file__).with_name("results")
    export_results(directory, trials, count, args.seed, category_id, pg_version, _EXPLAIN)
    print(f"已导出 {len(trials)} 轮测量结果至 {directory}，造数事务已回滚。")


if __name__ == "__main__":
    _main()
