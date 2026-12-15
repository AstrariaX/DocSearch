"""解析和分块阶段保留原文位置，完成编码后使用公共 Chunk。"""
from dataclasses import dataclass

from contracts import Chunk

__all__ = ["Chunk", "TextPage"]


@dataclass(frozen=True)
class TextPage:
    page_no: int | None
    content: str
