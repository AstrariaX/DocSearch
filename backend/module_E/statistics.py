from backend.db.connection import connect
from contracts import Dashboard
from . import repository


def get_dashboard_statistics() -> Dashboard:
    with connect() as conn:
        return repository.statistics(conn)
