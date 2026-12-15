"""应用与脚本共用。系统环境变量优先于根目录 .env。"""
import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
load_dotenv(ENV, encoding="utf-8-sig")
MODEL_DIR = ROOT / os.getenv("MODEL_DIR", ".models/bge-small-zh-v1.5")
MODEL_OFFLINE = os.getenv("MODEL_OFFLINE", "0") == "1"
MODEL_ID = "BAAI/bge-small-zh-v1.5"


def settings(test: bool = False) -> dict[str, str]:
    name = os.getenv("DB_NAME", "docsearch")
    target = os.getenv("TEST_DB_NAME", "docsearch_test") if test else name
    if test and (not target.endswith("_test") or target == name or len(target.encode()) > 63):
        raise ValueError("测试库须独立且以 _test 结尾，库名最多 63 字节")
    password = os.getenv("DB_PASSWORD")
    if not password:
        raise RuntimeError("请先运行 python -m backend.config 生成 .env 或设置 DB_PASSWORD")
    return dict(host=os.getenv("DB_HOST", "127.0.0.1"), port=os.getenv("DB_PORT", "55432"),
                user=os.getenv("DB_USER", "docsearch"), password=password, dbname=target)


if __name__ == "__main__":
    if not ENV.exists():
        template = (ROOT / ".env.example").read_text(encoding="utf-8")
        with ENV.open("x", encoding="utf-8") as f:
            f.write(template.replace("DB_PASSWORD=", "DB_PASSWORD=" + secrets.token_hex(24)))
        print("已创建本机专用 .env，请勿分享。")
    else:
        print("保留现有 .env。")
