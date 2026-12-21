"""分库执行样本测试和真实业务验收。主库只用于创建缺失的测试库。"""
import argparse
from backend.db.connection import connect, require_test
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(database, *args):
    env = dict(os.environ, TEST_DB_NAME=database, DOCSEARCH_TEST="1",
               MODEL_OFFLINE="1", HF_HUB_OFFLINE="1", PYTHONUTF8="1")
    print(database, *args, flush=True)
    subprocess.run([sys.executable, "-m", *args], cwd=ROOT, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--formal-only", action="store_true")
    args = parser.parse_args()
    if not args.formal_only:
        run("docsearch_merge_test", "backend.db.init", "--test", "--seed")
        run("docsearch_merge_test", "pytest", "-m", "not formal", "--db", "-q")

    run("docsearch_accept_test", "backend.db.init", "--test")
    os.environ["TEST_DB_NAME"] = "docsearch_accept_test"
    with connect(test=True) as conn:
        require_test(conn)
        if conn.execute("SELECT 1 FROM documents LIMIT 1").fetchone():
            raise SystemExit("验收库内已有文档，请核对来源。未删除任何数据。")
    run("docsearch_accept_test", "pytest", "-m", "formal", "--formal", "-q")


if __name__ == "__main__":
    main()
