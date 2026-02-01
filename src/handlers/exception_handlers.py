from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse

from src.handlers.exceptions import AppError
from src.logger import log


async def http_exception_handler(request: Request, exc: HTTPException):
    log.app.warning(
        "[HTTP %d] Ошибка: %s | URL: %s | Метод: %s",
        exc.status_code,
        exc.detail,
        request.url,
        request.method,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Произошла внутренняя ошибка сервера. Попробуйте позже."},
    )


async def app_exception_handler(request: Request, exc: AppError) -> JSONResponse:
    """
    Универсальный обработчик для всех AppException наследников.
    """

    content = {
        "detail": exc.message,
    }

    if exc.error_code:
        content["error_code"] = exc.error_code.value

    if exc.extra:
        content["extra"] = exc.extra

    # logger.error при статусе 500 и выше, иначе warning.
    if exc.status_code >= status.HTTP_500_INTERNAL_SERVER_ERROR:
        log.app.error(
            "[%d] %s | URL: %s | Method: %s",
            exc.status_code,
            exc.message,
            request.url,
            request.method,
            extra=exc.extra,
        )

    elif exc.status_code >= status.HTTP_400_BAD_REQUEST:
        log.app.warning(
            "[%d] %s | URL: %s",
            exc.status_code,
            exc.message,
            request.url,
            extra=exc.extra,
        )

    return JSONResponse(status_code=exc.status_code, content=content)
