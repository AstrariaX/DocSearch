"""python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"""
import psycopg
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from contracts import BASE_VERSION, ModelError, PendingModule
from backend import health
from backend.common import Failure, Health, Problem, Result
from backend.module_B import controller as documents
from backend.module_D import controller as search
from backend.module_E import controller as analytics

ERRORS = {
    400: ("INVALID", "输入或文件无效"),
    404: ("NOT_FOUND", "资源不存在"),
    405: ("METHOD", "请求方法不支持"),
    409: ("CONFLICT", "数据重复或关联冲突"),
    413: ("TOO_LARGE", "文件超过 20 MiB"),
    422: ("VALIDATION", "请求参数或上传内容不符合契约"),
    500: ("INTERNAL", "内部处理失败"),
    501: ("PENDING", "功能开发中，尚未交付"),
    503: ("UNAVAILABLE", "数据库或模型暂不可用"),
}


def failure(status: int):
    code, message = ERRORS.get(status, ("HTTP_ERROR", "请求失败"))
    body = Failure(error=Problem(code=code, message=message))
    return JSONResponse(body.model_dump(), status_code=status)


def create_app() -> FastAPI:
    application = FastAPI(title="DocSearch", version=BASE_VERSION)
    api = APIRouter(prefix="/api", responses={
        n: {"model": Failure, "description": message} for n, (_, message) in ERRORS.items()
    })

    @api.get("/health", response_model=Result[Health], tags=["A · 状态"])
    def status():
        return {"data": health.health()}

    for module in (documents, search, analytics):
        api.include_router(module.router)
    application.include_router(api)

    @application.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return failure(exc.status_code)

    def handler(status_code):
        async def clean_error(request: Request, exc: Exception):
            return failure(status_code)
        return clean_error

    for error, status_code in (
        (RequestValidationError, 422), (ValueError, 400), (LookupError, 404),
        (psycopg.IntegrityError, 409), (psycopg.OperationalError, 503),
        (health.Unavailable, 503), (ModelError, 503), (PendingModule, 501),
        (Exception, 500),
    ):
        application.add_exception_handler(error, handler(status_code))
    return application


app = create_app()
