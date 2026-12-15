import os
import json
import math

import psycopg
from psycopg import Connection
from backend.config import settings
from contracts import DIM


def connect(*, test: bool = False) -> Connection:
    """上下文退出自动提交或回滚并关闭。测试进程强制走测试库。"""
    test = test or os.getenv("DOCSEARCH_TEST") == "1"
    params = settings(test)
    try:
        conn = psycopg.connect(**params, connect_timeout=5, options="-c timezone=UTC")
    except psycopg.OperationalError as exc:
        # 不让测试框架在调用栈里展开含密码的 psycopg 内部参数。
        raise psycopg.OperationalError(
            f"数据库连接失败（{type(exc).__name__}），请检查服务、端口、网络和 .env"
        ) from None
    if test and conn.info.dbname != params["dbname"]:
        conn.close()
        raise RuntimeError("连接目标与指定测试库不符")
    return conn


def require_test(conn: Connection) -> None:
    if conn.info.dbname != settings(True)["dbname"]:
        raise RuntimeError("禁止在非测试库进行此操作")


def vector_param(values: list[float]) -> str:
    if len(values) != DIM or not all(type(x) is float and math.isfinite(x) for x in values):
        raise ValueError("向量须为 512 个有限浮点数")
    if not any(values):
        raise ValueError("余弦距离不接受零向量")
    return json.dumps(values, allow_nan=False)
