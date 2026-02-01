from typing import Generic, TypeVar

from sqlalchemy import delete, exists, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.api.types import SessionDep
from src.database import Base
from src.logger import log
from src.utils.id import generate_unique_id

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    def __init__(self, model: type[ModelType], session: SessionDep):
        self.model = model
        self.session = session

    async def _create(self, **kwargs) -> ModelType:
        """Создает новый объект модели в базе данных.

        Args:
            session: Сессия базы данных
            **kwargs: Атрибуты для создания объекта

        Returns:
            Созданный объект модели
        """
        try:
            obj = self.model(**kwargs)
            self.session.add(obj)
            await self.session.commit()
            await self.session.refresh(obj)
            return obj
        except Exception as e:
            log.app.exception("Ошибка при создании %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось создать {self.model.__name__}") from e

    async def _create_with_session(self, session: AsyncSession, **kwargs) -> ModelType:
        """
        Создаёт новый объект модели в базе данных в рамках переданной сессии.

        Args:
            session (AsyncSession): Активная сессия базы данных, в которой будет создан объект.
            **kwargs: Атрибуты для создания объекта модели.

        Returns:
            ModelType: Созданный и обновлённый (через `refresh`) объект модели.

        Raises:
            SQLAlchemyError: В случае ошибки при создании объекта.
        """
        try:
            obj = self.model(**kwargs)
            session.add(obj)
            await session.flush()
            await session.refresh(obj)
            return obj
        except Exception as e:
            log.app.exception("Ошибка при создании %s в сессии", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось создать {self.model.__name__}") from e

    async def _create_or_link_with_related_update(
        self,
        session: AsyncSession,
        get_filter: dict,
        create_data: dict,
        link_table: type,
        link_data: dict,
        related_obj: Base | None = None,
        related_update_data: dict | None = None,
    ) -> tuple[ModelType, bool, bool]:
        """
        Создает основной объект, если он не существует, и привязывает его к другому через таблицу связей.

        Args:
            session: Активная сессия базы данных.
            get_filter: Фильтр для поиска существующего основного объекта.
            create_data: Данные для создания основного объекта.
            link_table: Таблица связей (модель).
            link_data: Данные для вставки в таблицу связей.
            related_obj: (Необязательно) объект, который нужно обновить.
            related_update_data: (Необязательно) поля для обновления связанного объекта.

        Returns:
            Tuple:
            - объект (существующий или созданный),
            - was_created (bool),
            - link_created (bool)
        """
        # 1. Попробовать получить основной объект
        result = await session.execute(select(self.model).filter_by(**get_filter))
        obj = result.scalar_one_or_none()
        was_created = False
        link_created = False

        if obj:
            link_data["card_id"] = obj.id
        else:
            obj = self.model(**create_data)
            session.add(obj)
            was_created = True

        # 2. Проверить существование связи
        link_query = select(link_table).filter_by(**link_data)
        link_result = await session.execute(link_query)
        link = link_result.scalar_one_or_none()

        if not link:
            session.add(link_table(**link_data))
            link_created = True

        # 3. Обновить связанный объект, если нужно
        if related_obj and related_update_data:
            for key, value in related_update_data.items():
                setattr(related_obj, key, value)
            session.add(related_obj)

        return obj, was_created, link_created

    async def _get(self, **kwargs) -> ModelType | None:
        """Получает один объект модели по заданным параметрам.

        Args:
            session: Сессия базы данных
            **kwargs: Параметры фильтрации

        Returns:
            Найденный объект или None
        """
        try:
            query = select(self.model).filter_by(**kwargs)
            result = await self.session.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            log.app.exception("Ошибка при получении %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось получить {self.model.__name__}") from e

    async def _get_with_session(self, session: AsyncSession, **kwargs) -> ModelType | None:
        """
        Получает один объект модели по заданным параметрам, используя переданную сессию.

        Args:
            session: Активная сессия базы данных
            **kwargs: Параметры фильтрации

        Returns:
            Найденный объект или None
        """
        try:
            query = select(self.model).filter_by(**kwargs)
            result = await session.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            log.app.exception("Ошибка при получении %s с сессией", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось получить {self.model.__name__}") from e

    async def _create_if_not_exists(self, **kwargs) -> ModelType:
        """Создает новый объект модели в базе данных, если он не существует.

        Args:
            session: Сессия базы данных
            **kwargs: Атрибуты для создания объекта

        Returns:
            Созданный объект модели
        """
        try:
            obj = await self._get(**kwargs)
            created = False

            if not obj:
                obj = await self._create(**kwargs)
                created = True
            return obj, created

        except Exception as e:
            log.app.exception("Ошибка при создании объекта %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось создать объект {self.model.__name__}") from e

    async def _upsert_related_items(
        self,
        related_model: type[Base],
        parent_id_value: str,
        items_data: list[dict],
        foreign_key_field: str,
        id_field: str = "id",
    ) -> tuple[list[Base], list[str]]:
        """
        Обновляет или создает связанные записи. Удаляет те, которых больше нет в списке.

        Returns:
            Tuple: (Список окончательных объектов, Список изменений для логирования)
        """
        try:
            result = await self.session.execute(
                select(related_model).filter(getattr(related_model, foreign_key_field) == parent_id_value)
            )
            existing_items = {getattr(item, id_field): item for item in result.scalars().all()}
            updated_ids = set()
            final_items = []
            changes = []

            for item_dict in items_data:
                item_id = item_dict.get(id_field)
                if item_id and item_id in existing_items:
                    item_obj = existing_items[item_id]
                    for attr, value in item_dict.items():
                        if attr != id_field and hasattr(item_obj, attr):
                            old_value = getattr(item_obj, attr)
                            if old_value != value:
                                setattr(item_obj, attr, value)
                                changes.append(f"[{item_obj.id}] {attr}: {old_value} → {value}")
                    updated_ids.add(item_id)
                    final_items.append(item_obj)
                else:
                    new_id = item_id or await generate_unique_id(self.session, "order_items")
                    new_item = related_model(
                        **{**item_dict, foreign_key_field: parent_id_value},
                        **({id_field: new_id} if new_id else {}),
                    )
                    self.session.add(new_item)
                    changes.append(f"Создан новый товар {item_dict.get('product_name')} (ID: {new_id})")
                    final_items.append(new_item)
                    updated_ids.add(new_id)

            for item_id, item in existing_items.items():
                if item_id not in updated_ids:
                    await self.session.delete(item)
                    changes.append(f"Удален товар {getattr(item, 'product_name', item_id)} (ID: {item_id})")

            await self.session.commit()
            return final_items, changes

        except Exception as e:
            log.app.exception("Ошибка при upsert объектов %s", related_model.__name__)
            raise SQLAlchemyError(f"Не удалось обновить связанные объекты {related_model.__name__}") from e

    async def _upsert_related_items_with_session(
        self,
        session: AsyncSession,
        related_model: type[Base],
        parent_id_value: str,
        items_data: list[dict],
        foreign_key_field: str,
        id_field: str = "id",
    ) -> tuple[list[Base], list[str]]:
        """
        Обновляет или создает связанные записи. Удаляет те, которых больше нет в списке.
        Использует уже открытую сессию.
        """
        try:
            result = await session.execute(
                select(related_model).filter(getattr(related_model, foreign_key_field) == parent_id_value)
            )
            existing_items = {getattr(item, id_field): item for item in result.scalars().all()}
            updated_ids = set()
            final_items = []
            changes = []

            for item_dict in items_data:
                item_id = item_dict.get(id_field)
                if item_id and item_id in existing_items:
                    item_obj = existing_items[item_id]
                    for attr, value in item_dict.items():
                        if attr != id_field and hasattr(item_obj, attr):
                            old_value = getattr(item_obj, attr)
                            if old_value != value:
                                setattr(item_obj, attr, value)
                                changes.append(f"[{item_obj.id}] {attr}: {old_value} → {value}")
                    updated_ids.add(item_id)
                    final_items.append(item_obj)
                else:
                    new_id = item_id or await generate_unique_id(session, "order_items")
                    new_item = related_model(
                        **{**item_dict, foreign_key_field: parent_id_value}, **({id_field: new_id} if new_id else {})
                    )
                    session.add(new_item)
                    changes.append(f"Создан новый объект {related_model.__name__} (ID: {new_id})")
                    final_items.append(new_item)
                    updated_ids.add(new_id)

            for item_id, item in existing_items.items():
                if item_id not in updated_ids:
                    await session.delete(item)
                    changes.append(f"Удален объект {related_model.__name__} (ID: {item_id})")

            return final_items, changes

        except Exception as e:
            log.app.exception("Ошибка при upsert объектов %s", related_model.__name__)
            raise SQLAlchemyError(f"Не удалось обновить связанные объекты {related_model.__name__}") from e

    async def _get_all(self, **kwargs) -> list[ModelType]:
        """Получает все объекты модели по заданным параметрам.

        Args:
            session: Сессия базы данных
            **kwargs: Параметры фильтрации

        Returns:
            Список найденных объектов
        """
        try:
            query = select(self.model).filter_by(**kwargs)
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            log.app.exception("Ошибка при получении всех объектов %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось получить все объекты {self.model.__name__}") from e

    async def _update(self, obj: ModelType, **kwargs) -> ModelType:
        """Обновляет существующий объект модели.

        Args:
            session: Сессия базы данных
            obj: Объект для обновления
            **kwargs: Новые значения атрибутов

        Returns:
            Обновленный объект
        """
        try:
            for key, value in kwargs.items():
                setattr(obj, key, value)
            self.session.add(obj)
            await self.session.commit()
            await self.session.refresh(obj)
            return obj
        except Exception as e:
            log.app.exception("Ошибка при обновлении объекта %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось обновить объект {self.model.__name__}") from e

    async def _get_and_update_with_optional_link(
        self,
        session: AsyncSession,
        object_id: str,
        id_field: str = "id",
        update_data: dict | None = None,
        not_found_exc: Exception | None = None,
        link_table: type | None = None,
        link_filter: dict | None = None,
        link_values: dict | None = None,
    ) -> ModelType:
        """
        Получает объект по ID, обновляет его и (опционально) добавляет связь через link_table.

        Args:
            session: Активная сессия.
            object_id: ID объекта.
            id_field: Название поля ID (по умолчанию "id").
            update_data: Данные для обновления объекта.
            not_found_exc: Исключение, если объект не найден.
            link_table: Таблица связи (например, ClientCard).
            link_filter: Фильтр для проверки существующей связи.
            link_values: Данные для вставки в таблицу связи.

        Returns:
            Обновленный объект модели.
        """
        update_data = update_data or {}

        result = await session.execute(select(self.model).where(getattr(self.model, id_field) == object_id))
        obj = result.scalar_one_or_none()

        if not obj:
            log.app.warning("%s с ID %s не найден для обновления", self.model.__name__, object_id)
            raise not_found_exc or ValueError(f"{self.model.__name__} not found")

        # Обработка связи, если передана
        if link_table and link_filter and link_values:
            link_exists = await session.execute(
                select(exists().where(*[getattr(link_table, k) == v for k, v in link_filter.items()]))
            )
            if not link_exists.scalar():
                session.add(link_table(**link_values))

        # Обновление объекта
        for key, value in update_data.items():
            setattr(obj, key, value)

        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        return obj

    async def _update_with_session(self, session: AsyncSession, obj: ModelType, **kwargs) -> ModelType:
        """Обновляет объект модели в рамках переданной сессии."""
        try:
            for key, value in kwargs.items():
                setattr(obj, key, value)
            session.add(obj)
            await session.flush()
            await session.refresh(obj)
            return obj
        except Exception as e:
            log.app.exception("Ошибка при обновлении объекта %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось обновить объект {self.model.__name__}") from e

    async def _delete(self, obj: ModelType) -> None:
        """Удаляет объект из базы данных.

        Args:
            session: Сессия базы данных
            obj: Объект для удаления
        """
        try:
            await self.session.delete(obj)
            await self.session.commit()
        except Exception as e:
            log.app.exception("Ошибка при удалении объекта %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось удалить объект {self.model.__name__}") from e

    async def _delete_if_exists(self, **kwargs) -> bool:
        """
        Удаляет объект, если он существует.

        Args:
            **kwargs: Параметры фильтрации (например, id=...).

        Returns:
            True — если объект был найден и удалён, False — если объект не найден.
        """
        try:
            query = select(self.model).filter_by(**kwargs)
            result = await self.session.execute(query)
            obj = result.scalar_one_or_none()

            if obj is None:
                return False

            await self.session.delete(obj)
            await self.session.commit()
            # TODO здесь был success
            log.app.info("%s с параметрами %s успешно удалён", self.model.__name__, kwargs)
            return True
        except Exception as e:
            log.app.exception("Ошибка при удалении %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось удалить {self.model.__name__}") from e

    async def _delete_with_related(self, related_fields: list[str], **kwargs) -> bool:
        """
        Удаляет объект и связанные с ним элементы в одной сессии.

        Args:
            related_fields: Список полей со связями, например: ["items"]
            **kwargs: Параметры фильтрации объекта (например, id="xyz")

        Returns:
            True — если объект найден и удалён, False — если объект не найден
        """
        try:
            load_options = [joinedload(getattr(self.model, field)) for field in related_fields]
            query = select(self.model).filter_by(**kwargs)
            for option in load_options:
                query = query.options(option)

            result = await self.session.execute(query)
            obj = result.scalars().first()

            if not obj:
                return False

            for field in related_fields:
                related_items = getattr(obj, field, [])
                for item in related_items:
                    await self.session.delete(item)

            await self.session.delete(obj)
            await self.session.commit()
            # TODO здесь был success
            log.app.info("%s с фильтрами %s и связанными объектами успешно удалён", self.model.__name__, kwargs)
            return True
        except Exception as e:
            log.app.exception("Ошибка при удалении %s с зависимостями", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось удалить {self.model.__name__} с зависимостями") from e

    async def _delete_with_session(self, session: AsyncSession, obj_id: str) -> bool:
        """Удаляет объект модели по ID в рамках переданной сессии."""
        try:
            result = await session.execute(select(self.model).where(self.model.id == obj_id))
            obj = result.scalar_one_or_none()
            if not obj:
                log.app.warning("%s с ID %s не найден для удаления", self.model.__name__, obj_id)
                return False
            await session.delete(obj)
            await session.flush()
            return True
        except Exception as e:
            log.app.exception("Ошибка при удалении объекта %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось удалить объект {self.model.__name__}") from e

    async def _exists(self, **kwargs) -> bool:
        """Проверяет существование объекта по id.

        Args:
            session: Сессия базы данных
            **kwargs: Должен содержать id для проверки

        Returns:
            True если объект существует, иначе False
        """
        try:
            query = select(exists().where(self.model.id == kwargs["id"]))
            result = await self.session.execute(query)
            return result.scalar_one_or_none() is not None
        except Exception as e:
            log.app.exception("Ошибка при проверке существования объекта %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось проверить существование объекта {self.model.__name__}") from e

    async def _filter(self, **kwargs) -> list[ModelType]:
        """Фильтрует объекты по заданным параметрам.

        Args:
            session: Сессия базы данных
            **kwargs: Параметры фильтрации

        Returns:
            Список отфильтрованных объектов
        """
        try:
            query = select(self.model).filter_by(**kwargs)
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            log.app.exception("Ошибка при фильтрации объектов %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось отфильтровать объекты {self.model.__name__}") from e

    async def _filter_with_options(
        self,
        filters: dict | None = None,
        options: list | None = None,
        offset: int | None = None,
        limit: int | None = None,
        extra_conditions: list | None = None,
        joins: list | None = None,
        order_by: list | None = None,
    ) -> list[ModelType]:
        """
        Фильтрация объектов с поддержкой options и пагинации.

        Args:
            filters: Параметры фильтрации
            options: Список опций загрузки (joinedload и др.)
            offset: Сколько записей пропустить
            limit: Сколько записей вернуть

        Returns:
            Список отфильтрованных объектов
        """
        filters = filters or {}
        options = options or []
        extra_conditions = extra_conditions or []
        joins = joins or []
        order_by = order_by or []

        try:
            query = select(self.model)

            for join_model in joins:
                query = query.join(join_model)

            query = query.filter_by(**filters)

            for condition in extra_conditions:
                query = query.where(condition)

            for opt in options:
                query = query.options(opt)

            for ob in order_by:
                if ob is not None:
                    query = query.order_by(ob)

            if offset is not None:
                query = query.offset(offset)
            if limit is not None:
                query = query.limit(limit)

            result = await self.session.execute(query)
            return result.unique().scalars().all()

        except Exception as e:
            log.app.exception("Ошибка при фильтрации %s с options", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось отфильтровать {self.model.__name__}") from e

    async def _delete_all(self) -> None:
        """Удаляет все объекты модели."""
        try:
            stmt = delete(self.model)
            await self.session.execute(stmt)
            await self.session.commit()
            # TODO здесь был success
            log.app.info("Все объекты %s успешно удалены", self.model.__name__)
        except Exception as e:
            log.app.exception("Ошибка при удалении всех объектов %s", self.model.__name__)
            raise SQLAlchemyError(f"Не удалось удалить все объекты {self.model.__name__}") from e
