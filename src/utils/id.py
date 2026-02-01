import random
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import text


async def generate_unique_id(db: AsyncSession, table_name: str, id_length: int = 10) -> str:
    """
    Генерирует уникальный ID для указанной таблицы.

    :param db: Асинхронная сессия БД.
    :param table_name: Название таблицы.
    :param id_length: Длина ID (по умолчанию 10).
    :return: Уникальный ID.
    """
    if db is None:
        msg = "Database session cannot be `None`"
        raise ValueError(msg)

    while True:
        new_id = uuid.uuid4().hex[:id_length]
        query = text(f"SELECT id FROM {table_name} WHERE id = :id")  # noqa: S608

        result = await db.execute(query, {"id": new_id})
        existing_id = result.scalar()

        if not existing_id:
            return new_id


async def generate_unique_number_id(db: AsyncSession, table_name: str) -> str:
    """
    Генерирует уникальный числовой ID (номер заказа).

    :param db: Асинхронная сессия БД.
    :param table_name: Название таблицы.
    :return: Уникальный числовой ID.
    """
    if db is None:
        msg = "Database session cannot be `None`"
        raise ValueError(msg)

    while True:
        unique_id = str(random.randint(10000000, 99999999))  # noqa: S311
        query = text(f"SELECT 1 FROM {table_name} WHERE order_number = :order_number")  # noqa: S608

        result = await db.execute(query, {"order_number": unique_id})
        if result.scalar() is None:
            return unique_id
