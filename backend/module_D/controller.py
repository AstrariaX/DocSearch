from fastapi import APIRouter
from backend.common import Result
from contracts import Hit
from . import service
from .schemas import Search

router = APIRouter(prefix="/search", tags=["D · 智能检索"])


@router.post("/keyword", response_model=Result[list[Hit]])
def keyword(body: Search):
    return {"data": service.keyword_search(**body.model_dump())}


@router.post("/semantic", response_model=Result[list[Hit]])
def semantic(body: Search):
    return {"data": service.semantic_search(**body.model_dump())}
