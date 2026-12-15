"""只供后端使用的响应模型。"""
from typing import Annotated, Generic, Literal, TypeVar
from fastapi import Path, Query
from pydantic import BaseModel, ConfigDict, PositiveInt

T = TypeVar("T")
Key = Annotated[int, Path(gt=0)]
PageNumber = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Result(BaseModel, Generic[T]):
    data: T
    error: None = None


class Problem(BaseModel):
    code: str
    message: str


class Failure(BaseModel):
    data: None = None
    error: Problem


class Identity(BaseModel):
    id: PositiveInt


class Page(BaseModel, Generic[T]):
    items: list[T]
    page: PositiveInt
    page_size: PositiveInt
    total: int


def paginate(rows: list[T], page: int, size: int) -> dict:
    start = (page - 1) * size
    return dict(items=rows[start:start + size], page=page, page_size=size, total=len(rows))


class Health(BaseModel):
    status: Literal["ok"]
    database: Literal["connected"]
    pgvector: str
    version: str
    mock: bool = False
