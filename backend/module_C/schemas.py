from dataclasses import dataclass
from contracts import Chunk

__all__ = ["Chunk", "TextPage"]


@dataclass(frozen=True)
class TextPage:
    page_no: int | None
    content: str
