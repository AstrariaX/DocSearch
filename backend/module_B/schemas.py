from pydantic import Field, PositiveInt
from backend.common import Input


class CategoryName(Input):
    name: str = Field(min_length=1, max_length=80)


class TagName(Input):
    name: str = Field(min_length=1, max_length=40)


class Metadata(Input):
    title: str = Field(min_length=1, max_length=200)
    category_id: PositiveInt | None = None
    tag_ids: list[PositiveInt] = Field(default_factory=list)
