from collections.abc import Callable, Sequence
from enum import Enum
from typing import (
    Annotated,
    Any,
    Protocol,
    Required,
    TypedDict,
)

from fastapi import (
    Depends,
    params,  # Для Depends
)
from fastapi.routing import APIRoute, BaseRoute
from fastapi.types import IncEx
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from src.database import db_manager

SessionDep = Annotated[AsyncSession, Depends(db_manager.session_getter)]


class ServiceCreateProtocol(Protocol):
    async def create(self, data: dict[str, Any]): ...


class ServiceGetByIdProtocol(Protocol):
    async def get_by_id(self, id_: str | int): ...


class ServiceGetAllProtocol(Protocol):
    async def get_all(self): ...


class ServiceUpdateProtocol(Protocol):
    async def update(self, id_: str | int, data: dict[str, Any]): ...


class ServiceDeleteProtocol(Protocol):
    async def delete(self, id_: str | int): ...


class ServiceProtocol(
    ServiceCreateProtocol,
    ServiceGetByIdProtocol,
    ServiceGetAllProtocol,
    ServiceUpdateProtocol,
    ServiceDeleteProtocol,
):
    pass


type AnyServiceProtocol = (
    ServiceCreateProtocol
    | ServiceGetByIdProtocol
    | ServiceGetAllProtocol
    | ServiceUpdateProtocol
    | ServiceDeleteProtocol
)


class RouterParams(TypedDict, total=False):
    path: Required[str]
    response_model: Any
    status_code: int | None
    tags: list[str | Enum] | None
    dependencies: Sequence[params.Depends] | None
    summary: str | None
    description: str | None
    response_description: str
    responses: dict[int | str, dict[str, Any]] | None
    deprecated: bool | None
    operation_id: str | None
    response_model_include: IncEx | None
    response_model_exclude: IncEx | None
    response_model_by_alias: bool
    response_model_exclude_unset: bool
    response_model_exclude_defaults: bool
    response_model_exclude_none: bool
    include_in_schema: bool
    response_class: type[Response]
    name: str | None
    callbacks: list[BaseRoute] | None
    openapi_extra: dict[str, Any] | None
    generate_unique_id_function: Callable[[APIRoute], str]
