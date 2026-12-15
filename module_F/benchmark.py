from psycopg import Connection
from contracts import PendingModule, Trial


def benchmark(conn: Connection) -> list[Trial]:
    raise PendingModule("module_F.benchmark.benchmark 尚待 F 实现")
