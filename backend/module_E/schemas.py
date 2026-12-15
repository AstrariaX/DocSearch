from pydantic import AwareDatetime, BaseModel, NonNegativeInt, PositiveInt
from contracts import Mode


class HistoryItem(BaseModel):
    id: PositiveInt
    query: str
    mode: Mode
    category_id: PositiveInt | None
    result_count: NonNegativeInt
    searched_at: AwareDatetime
