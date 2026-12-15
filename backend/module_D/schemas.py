from pydantic import Field, PositiveInt
from backend.common import Input


class Search(Input):
    query: str = Field(min_length=1, max_length=500)
    category_id: PositiveInt | None = None
    limit: int = Field(default=5, ge=1, le=50)
