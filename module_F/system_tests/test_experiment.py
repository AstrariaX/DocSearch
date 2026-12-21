"""性能实验的边界、可复现性与事务隔离。"""
import json
from types import SimpleNamespace

import pytest

from backend.db.connection import connect, require_test
from module_F.benchmark import benchmark
from module_F.generate_data import generate_data


@pytest.mark.parametrize("run", [benchmark, lambda db: generate_data(db, 1)])
def test_refuses_wrong_database_before_sql(monkeypatch, run):
    monkeypatch.setenv("DB_PASSWORD", "test-only")
    monkeypatch.setenv("DB_NAME", "not_a_test_database")
    monkeypatch.setenv("TEST_DB_NAME", "isolated_test")
    db = SimpleNamespace(info=SimpleNamespace(dbname="not_a_test_database"))
    with pytest.raises(RuntimeError, match="非测试库"):
        run(db)
    db.info.dbname = "isolated_test"
    monkeypatch.delenv("DOCSEARCH_TEST")
    with pytest.raises(RuntimeError, match="DOCSEARCH_TEST"):
        run(db)


@pytest.fixture
def conn():
    with connect(test=True) as db, db.transaction(force_rollback=True):
        require_test(db)
        yield db


@pytest.mark.db
def test_generator_checks_counts(conn):
    assert generate_data(conn, 0) == 0
    for count, seed in ((-1, 42), (True, 42), (3.5, 42), (3, False)):
        with pytest.raises(ValueError):
            generate_data(conn, count, seed)


@pytest.mark.db
def test_seed_replays_content_and_appends_without_collisions(conn):
    # 不比较自增 ID 和时间戳，回滚不会重置序列。
    def snapshot():
        return conn.execute("""
            SELECT d.filename, d.title, d.file_bytes, c.name, t.name, b.content
            FROM documents d
            JOIN categories c ON c.id = d.category_id
            JOIN document_tags dt ON dt.document_id = d.id
            JOIN tags t ON t.id = dt.tag_id
            JOIN document_chunks b ON b.document_id = d.id
            JOIN search_history h ON h.query = d.title AND h.category_id = c.id
            WHERE t.name = 'F性能实验' AND b.chunk_index = 0
            ORDER BY d.id
        """).fetchall()

    before = snapshot()
    with conn.transaction(force_rollback=True):
        assert generate_data(conn, 200) == 200
        sample = snapshot()[len(before):]
        assert len(sample) == 200 and len({row[3] for row in sample}) == 100
        assert all(bytes(row[2]).decode() == row[1] == row[5] for row in sample)
    assert snapshot() == before
    assert generate_data(conn, 200, 42) == 200
    assert snapshot() == before + sample
    assert generate_data(conn, 200, 42) == 200
    assert len(snapshot()) == len(before) + 400


@pytest.mark.db
def test_trials_match_raw_plans_and_leave_no_copy(conn):
    assert generate_data(conn, 300) == 300
    docs = conn.execute("SELECT count(*) FROM documents").fetchone()
    trials = benchmark(conn)
    assert [t.indexed for t in trials] == [False] * 5 + [True] * 5
    assert len({t.rows for t in trials}) == 1
    for trial in trials:
        raw, = json.loads(trial.plan)
        assert type(trial.rows) is int
        assert raw["Plan"]["Actual Rows"] == trial.rows > 0
        assert raw["Execution Time"] == trial.execution_ms >= 0
        assert "Local Hit Blocks" in raw["Plan"]
    assert conn.execute("SELECT to_regclass('pg_temp.f_documents')").fetchone() == (None,)
    assert conn.execute("SELECT count(*) FROM documents").fetchone() == docs
