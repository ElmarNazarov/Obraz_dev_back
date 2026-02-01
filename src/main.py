from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.__version__ import VERSION
from src.api.v1._internal.healthcheck.schema import (
    HealthCheckResponse,
    HealthCheckStatus,
    HealthCheckType,
    StatusType,
)


# ENV
from src.config import settings
from src.database.manager import db_manager
from src.handlers.exception_handlers import app_exception_handler, global_exception_handler, http_exception_handler
from src.handlers.exceptions import AppError
from src.logger import log
from src.middleware import MetricsMiddleware, RequestAccessMiddleware
from src.observability import init_observability

log.configure_logging()

@asynccontextmanager
async def lifespan(app_: FastAPI) -> AsyncGenerator[None, None]:
    log.system.info("FastAPI запущен в окружении: %s", settings.env)

    yield
    await db_manager.engine.dispose()
    log.system.info("Пул бд очищен")

    log.system.info("FastAPI остановлен")


app = FastAPI(
    title=settings.app.name,
    version=VERSION,
    lifespan=lifespan,
)


# Подключение кастомных обработчиков ошибок
app.add_exception_handler(AppError, app_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)

# CORS Middleware (Разрешает доступ со всех доменов)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-File-Type"],
)


# ПОРЯДОК ВАЖЕН! ТОТ КТО ОБЪЯВЛЕН ПОСЛЕДНИМ, СРАБОТАЕТ ПЕРВЫМ!
app.add_middleware(MetricsMiddleware)
app.add_middleware(RequestAccessMiddleware)


init_observability(app=app)


# Тестовый корневой эндпоинт
@app.get("/")
def read_root():
    return {"message": "API запущен"}


@app.get("/health", include_in_schema=False)
async def healthcheck(request: Request) -> JSONResponse:
    overall_status: StatusType = "healthy"
    status_code = status.HTTP_200_OK
    checks: HealthCheckType = {}

    health_checkers = [
        
    ]

    for checker in health_checkers:
        check_status: HealthCheckStatus = await checker.check()
        if check_status.status == "unhealthy":
            status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
            overall_status = "unhealthy"
        checks[checker.name] = check_status

    return JSONResponse(
        status_code=status_code,
        content=HealthCheckResponse(status=overall_status, checks=checks).model_dump(exclude_none=True),
    )
