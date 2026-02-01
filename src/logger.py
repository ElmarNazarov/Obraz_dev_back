import contextvars
import json
import logging
import sys
from datetime import datetime
from typing import override

from src.config import LogLevel, settings
from src.utils.time import MOSCOW_TZ

request_id_ctx_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="")

APP_FMT = (
    "time=%(asctime)s "
    "level=%(levelname)s "
    "name=%(name)s "
    "pid=%(process)d "
    "caller=%(pathname)s:%(lineno)d "
    "request_id=%(request_id)s "
    "msg=%(message)s"
)
# fmt: off
SYSTEM_FMT = (
    "time=%(asctime)s "
    "level=%(levelname)s "
    "name=%(name)s "
    "pid=%(process)d "
    "caller=%(pathname)s:%(lineno)d "
    "msg=%(message)s"
)
# fmt: on
DATE_FMT: str = "%Y-%m-%dT%H:%M:%S"


class LogFormatter(logging.Formatter):
    @staticmethod
    def _format_time_to_moscow_tz(record: logging.LogRecord, datefmt: str | None = None) -> str:
        dt = datetime.fromtimestamp(record.created, tz=MOSCOW_TZ)
        if datefmt is not None:
            return dt.strftime(datefmt)
        return dt.isoformat(timespec="seconds")

    def _escape_message(self, record: logging.LogRecord) -> str:
        message = record.getMessage()
        if any(c in message for c in '"= \n\r\t'):
            record.msg = json.dumps(message, ensure_ascii=False)
            record.args = ()
        return super().format(record)

    @override
    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:
        return self._format_time_to_moscow_tz(record=record, datefmt=datefmt)

    @override
    def format(self, record: logging.LogRecord) -> str:
        return self._escape_message(record=record)


class RequestIdFilter(logging.Filter):
    @override
    def filter(self, record: logging.LogRecord):
        request_id = request_id_ctx_var.get("")
        record.__dict__["request_id"] = request_id
        return True


class Logger:
    def __init__(
        self,
        app_formatter: logging.Formatter = LogFormatter(fmt=APP_FMT, datefmt=DATE_FMT),
        system_formatter: logging.Formatter = LogFormatter(fmt=SYSTEM_FMT, datefmt=DATE_FMT),
        app_log_level: LogLevel = settings.app.log_level,
        system_log_level: LogLevel = settings.server.log_level,
    ):
        self._app_log_level = app_log_level
        self._system_log_level = system_log_level

        self._app_formatter = app_formatter
        self._system_formatter = system_formatter

        self._configured = False  # Один раз конфигурируем

        self._app_logger = logging.getLogger("app")
        self._system_logger = logging.getLogger("system")

    def _configure_app_logger(self) -> None:
        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setLevel(logging.DEBUG)
        stdout_handler.addFilter(lambda record: record.levelno < logging.ERROR)
        stdout_handler.setFormatter(self._app_formatter)

        stderr_handler = logging.StreamHandler(sys.stderr)
        stderr_handler.setLevel(logging.ERROR)
        stderr_handler.setFormatter(self._app_formatter)

        self._app_logger.addHandler(stdout_handler)
        self._app_logger.addHandler(stderr_handler)
        self._app_logger.addFilter(RequestIdFilter())
        self._app_logger.setLevel(self._app_log_level)
        self._app_logger.propagate = False

    def _configure_system_logger(self) -> None:
        stderr_handler = logging.StreamHandler(sys.stderr)
        stderr_handler.setFormatter(self._system_formatter)
        self._system_logger.addHandler(stderr_handler)
        self._system_logger.setLevel(self._system_log_level)
        self._system_logger.propagate = False

    def configure_logging(self) -> None:
        if self._configured:
            return
        self._configure_app_logger()
        self._configure_system_logger()

        self._configured = True

    @property
    def app(self) -> logging.Logger:
        return self._app_logger

    @property
    def system(self) -> logging.Logger:
        return self._system_logger


log = Logger()
