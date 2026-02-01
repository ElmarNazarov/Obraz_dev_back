from collections.abc import Callable, Sequence
from enum import Enum
from typing import Any, Self, TypedDict, Unpack

from fastapi import APIRouter, Depends, Response, params, status
from fastapi.datastructures import Default
from fastapi.routing import APIRoute, BaseRoute
from fastapi.types import IncEx
from pydantic import BaseModel

from src.api.types import (
    AnyServiceProtocol,
    ServiceCreateProtocol,
    ServiceDeleteProtocol,
    ServiceGetAllProtocol,
    ServiceGetByIdProtocol,
    ServiceUpdateProtocol,
)
from src.logger import log

type _Path = str


class _EndpointBuilderRouterParams(TypedDict, total=False):
    path: str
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


def _normalize_item_id(item_id: int | str) -> int | str:
    if isinstance(item_id, str) and item_id.isdigit() and not item_id.startswith("0"):
        num_id = int(item_id)
        item_id = num_id if num_id < 999999999 else item_id  # noqa: PLR2004
    return item_id


def _configure_router_kwargs_with_defaults(
    router_kwargs: _EndpointBuilderRouterParams,
    default_path: _Path,
    default_response_schema: Any,
    default_status: int,
    default_summary: str,
    default_description: str,
) -> None:
    router_kwargs.setdefault("path", default_path)
    router_kwargs.setdefault("response_model", default_response_schema)
    router_kwargs.setdefault("status_code", default_status)
    router_kwargs.setdefault("summary", default_summary)
    router_kwargs.setdefault("description", default_description)


class EndpointsBuilder:
    __slots__ = ("_model_name", "_response_schema", "_router", "_service_class")

    def __init__(
        self,
        router: APIRouter,
        model_name: str,
        service_class: type[AnyServiceProtocol],
        response_schema: type[BaseModel],
    ):
        self._router = router
        self._model_name = model_name
        self._service_class = service_class
        self._response_schema = response_schema

    def build_create(self, schema: type[BaseModel], **router_kwargs: Unpack[_EndpointBuilderRouterParams]) -> Self:
        _configure_router_kwargs_with_defaults(
            router_kwargs,
            default_path="",
            default_response_schema=self._response_schema,
            default_status=status.HTTP_201_CREATED,
            default_summary=f"Создать объект {self._model_name}",
            default_description=f"Создать новый объект {self._model_name.lower()}",
        )

        @self._router.post(**router_kwargs)
        async def create(data: schema, service: ServiceCreateProtocol = Depends(self._service_class)):
            result = await service.create(data.model_dump())
            log.system.info("%s создан успешно.", self._model_name)
            return self._response_schema.model_validate(result)

        return self

    def build_get(self, **router_kwargs: Unpack[_EndpointBuilderRouterParams]) -> Self:
        _configure_router_kwargs_with_defaults(
            router_kwargs,
            default_path="/{item_id}",
            default_response_schema=self._response_schema,
            default_status=status.HTTP_200_OK,
            default_summary=f"Получить объект {self._model_name} по ID",
            default_description=f"Возвращает объект {self._model_name} по ID",
        )

        @self._router.get(**router_kwargs)
        async def get_by_id(item_id: int | str, service: ServiceGetByIdProtocol = Depends(self._service_class)):
            item_id = _normalize_item_id(item_id)
            result = await service.get_by_id(item_id)
            log.system.info("%s Запись с ID %s найдена успешно.", self._model_name, item_id)
            return self._response_schema.model_validate(result)

        return self

    def build_get_all(self, **router_kwargs: Unpack[_EndpointBuilderRouterParams]) -> Self:
        _configure_router_kwargs_with_defaults(
            router_kwargs,
            default_path="",
            default_response_schema=list[self._response_schema],
            default_status=status.HTTP_200_OK,
            default_summary=f"Получить все объекты {self._model_name}",
            default_description=f"Возвращает список объектов {self._model_name}",
        )

        @self._router.get(**router_kwargs)
        async def get_all(service: ServiceGetAllProtocol = Depends(self._service_class)):
            result = await service.get_all()
            log.system.info("%s. Успешно получено %d записей.", self._model_name, len(result))
            return [self._response_schema.model_validate(record) for record in result]

        return self

    def build_update(self, schema: type[BaseModel], **router_kwargs: Unpack[_EndpointBuilderRouterParams]) -> Self:
        _configure_router_kwargs_with_defaults(
            router_kwargs,
            default_path="/{item_id}",
            default_response_schema=self._response_schema,
            default_status=status.HTTP_200_OK,
            default_summary=f"Обновляет объект {self._model_name} по ID",
            default_description=f"Обновляет объект {self._model_name.lower()} по ID",
        )

        @self._router.put(**router_kwargs)
        async def update(
            item_id: int | str, data: schema, service: ServiceUpdateProtocol = Depends(self._service_class)
        ):
            item_id = _normalize_item_id(item_id)
            result = await service.update(item_id, data.model_dump(exclude_unset=True))
            log.system.info("%s %s обновлен успешно.", self._model_name, item_id)
            return self._response_schema.model_validate(result)

        return self

    def build_delete(self, **router_kwargs: Unpack[_EndpointBuilderRouterParams]) -> Self:
        _configure_router_kwargs_with_defaults(
            router_kwargs,
            default_path="/{item_id}",
            default_response_schema=Default(None),
            default_status=status.HTTP_204_NO_CONTENT,
            default_summary=f"Удалить объект {self._model_name} по ID",
            default_description=f"Удаляет объект {self._model_name.lower()} по ID",
        )

        @self._router.delete(**router_kwargs)
        async def delete(item_id: int | str, service: ServiceDeleteProtocol = Depends(self._service_class)):
            item_id = _normalize_item_id(item_id)
            await service.delete(item_id)
            log.system.info("%s %s удалено успешно", self._model_name, item_id)

        return self
