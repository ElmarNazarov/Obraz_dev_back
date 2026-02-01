from __future__ import annotations

from abc import ABC, abstractmethod
from functools import wraps
from typing import TYPE_CHECKING, Any, ParamSpec

from .schema import HealthCheckStatus

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

    from redis.asyncio import Redis as AioRedis

_P = ParamSpec("_P")


def exception_handler(
    func: Callable[_P, Coroutine[Any, Any, None]],
) -> Callable[_P, Coroutine[Any, Any, HealthCheckStatus]]:
    @wraps(func)
    async def wrapper(*args: _P.args, **kwargs: _P.kwargs) -> HealthCheckStatus:
        try:
            await func(*args, **kwargs)
            return HealthCheckStatus(status="healthy")
        except Exception as e:
            return HealthCheckStatus(status="unhealthy", error=str(e))

    return wrapper


class HealthCheck(ABC):
    def __init__(self) -> None:
        self.name = self.__class__.__name__.removesuffix("HealthCheck")

    @abstractmethod
    async def check(self) -> HealthCheckStatus:
        raise NotImplementedError

