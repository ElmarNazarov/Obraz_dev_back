from typing import Any, Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class CRUDRepository(Generic[ModelType]):
    """
    Базовый легковесный репозиторий для работы с CRUD операциями.
    """

    def __init__(self, session: AsyncSession, model: type[ModelType]):
        self.session = session
        self.model = model

    async def create(self, data: dict[str, Any]) -> ModelType:
        """
        Создает и возвращает одну модель.
        :param data: Словарь из полей - значений модели.
        :return: Созданный объект.
        """
        obj = self.model(**data)
        self.session.add(obj)
        await self.session.flush()
        await self.session.refresh(obj)
        return obj

    async def get_by_id(self, item_id: int | str) -> ModelType | None:
        """
        Получает один объект по указанному ID.
        :param item_id: ID записи.
        :return: Найденный объект или None иначе.
        """
        return await self.session.get(self.model, item_id)

    async def get_all(self, limit: int | None = None, offset: int | None = None) -> list[ModelType]:
        """
        Получает все записи Модели со срезом и смещением.
        :param limit: Лимит записей.
        :param offset: Смещение начала поиска.
        :return: Список найденных записей.
        """
        stmt = select(self.model)
        if offset and offset > 0:
            stmt = stmt.offset(offset)
        if limit and limit > 0:
            stmt = stmt.limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update(self, item_id: int | str, data: dict[str, Any]) -> ModelType | None:
        """
        Обновление существующей записи.
        :param item_id: ID записи.
        :param data: Словарь с полем - новым значением.
        :return: Обновленная модель, если была найдена, None иначе.
        """
        obj = await self.get_by_id(item_id)
        if obj:
            for key, value in data.items():
                setattr(obj, key, value)
            await self.session.flush()
            await self.session.refresh(obj)
        return obj

    async def delete(self, item_id: int | str) -> bool:
        """
        Удаляет одну запись из БД.
        :param item_id: ID записи.
        :return: True если модель была найдена и удалена, False иначе.
        """
        obj = await self.get_by_id(item_id)
        if obj:
            await self.session.delete(obj)
            await self.session.flush()
            return True
        return False
