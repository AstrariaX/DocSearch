from contracts import Mode

calls: list[tuple[str, Mode, int, int | None]] = []


def record_search(query: str, mode: Mode, result_count: int, category_id: int | None = None) -> bool:
    calls.append((query, mode, result_count, category_id))
    return True
