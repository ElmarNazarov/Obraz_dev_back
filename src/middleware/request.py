import logging
import time
import uuid
from typing import Final

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from src.logger import log, request_id_ctx_var

REQUEST_ID_HEADER: Final[str] = "X-Request-Id"
MS_IN_SECOND: Final[int] = 1000

ACCESS_LOG_MESSAGE_FORMAT: Final[str] = "HTTP | method=%s | url=%s | status=%d | dur=%dms | ua=%s | size=%d"


class RequestAccessMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, logger: logging.Logger = log.app):
        self.log = logger
        super().__init__(app)

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        start_time = time.perf_counter()
        request_id = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex[:10]
        request_id_ctx_var.set(request_id)

        method: str = request.method
        full_url: str = str(request.url)
        user_agent: str = request.headers.get("user-agent", "-")

        response: Response = await call_next(request)

        status_code = response.status_code
        content_length = response.headers.get("content-length")
        response_size = int(content_length) if content_length else 0
        duration_ms = int((time.perf_counter() - start_time) * MS_IN_SECOND)

        log_args = (
            method,
            full_url,
            status_code,
            duration_ms,
            user_agent,
            response_size,
        )

        self.log.info(ACCESS_LOG_MESSAGE_FORMAT, *log_args)

        response.headers[REQUEST_ID_HEADER] = request_id
        return response
