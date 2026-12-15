from backend.db.status import extension_version
from backend.common import Health
from contracts import BASE_VERSION


class Unavailable(RuntimeError):
    pass


def health() -> Health:
    try:
        version = extension_version()
    except RuntimeError as exc:
        raise Unavailable() from exc
    if not version:
        raise Unavailable()
    return Health(status="ok", database="connected", pgvector=version, version=BASE_VERSION)
