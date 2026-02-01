import time
from typing import TypeAlias

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Match
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR
from starlette.types import ASGIApp

from src.__version__ import VERSION
from src.observability.prometheus.constants import (
    EXCEPTIONS,
    INFO,
    REQUESTS,
    REQUESTS_IN_PROGRESS,
    REQUESTS_PROCESSING_TIME,
    RESPONSES,
)

RequestPath: TypeAlias = str
RouteTemplatedPath: TypeAlias = str
IsHandledPath: TypeAlias = bool


class MetricsMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, version: str = VERSION) -> None:
        super().__init__(app)

        # TODO сделать в редисе
        self._path_cache: dict[RequestPath, tuple[RouteTemplatedPath, IsHandledPath]] = {}

        INFO.labels(version=version).inc()

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        method = request.method
        path, is_handled_path = self.get_path(request)
        if not is_handled_path:
            return await call_next(request)

        REQUESTS.labels(method=method, path=path).inc()
        REQUESTS_IN_PROGRESS.labels(method=method, path=path).inc()
        before_time = time.perf_counter()
        try:
            response = await call_next(request)
        except BaseException as e:
            status_code = HTTP_500_INTERNAL_SERVER_ERROR
            EXCEPTIONS.labels(method=method, path=path, exception_type=type(e).__name__).inc()
            raise e from None
        else:
            status_code = response.status_code
            after_time = time.perf_counter()
            total_time = after_time - before_time
            # EXEMPLAR DO NOT SUPPORTED FOR MULTIPROCESSING (GUNICORN)
            REQUESTS_PROCESSING_TIME.labels(method=method, path=path).observe(total_time)
        finally:
            RESPONSES.labels(method=method, path=path, status_code=status_code).inc()
            REQUESTS_IN_PROGRESS.labels(method=method, path=path).dec()

        return response

    def get_path(self, request: Request) -> tuple[RouteTemplatedPath, IsHandledPath]:
        path = request.url.path

        if cached := self._path_cache.get(path):
            return cached

        for route in request.app.routes:
            match, _child_scope = route.matches(request.scope)
            if match == Match.FULL:
                templated_path = route.path
                result = (templated_path, True)  # e.g. (/clients/{client_id}, True)
                self._path_cache[path] = result  # Кэшируем только обработанные пути
                return result

        # Кэшируем необработанный путь, чтобы избежать повторных поисков
        result = ("", False)
        self._path_cache[path] = result
        return result
