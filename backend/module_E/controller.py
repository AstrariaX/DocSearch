from fastapi import APIRouter
from backend.common import Page, PageNumber, PageSize, Result, paginate
from contracts import Dashboard
from . import service, statistics
from .schemas import HistoryItem

router = APIRouter(tags=["E · 统计与历史"])


@router.get("/history", response_model=Result[Page[HistoryItem]])
def history(page: PageNumber = 1, page_size: PageSize = 20):
    return {"data": paginate(service.list_history(), page, page_size)}


@router.get("/statistics", response_model=Result[Dashboard])
def dashboard():
    return {"data": statistics.get_dashboard_statistics()}
