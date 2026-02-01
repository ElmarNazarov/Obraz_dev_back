import pytest
import pytest_asyncio
from _pytest.monkeypatch import MonkeyPatch
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.pool import NullPool
from src.config import settings
from src.database import Base
from src.database.manager import DatabaseManager
from src.main import app

test_db_manager = DatabaseManager(url=settings.db.url, poolclass=NullPool)


async def _truncate_all_tables():
    tables = Base.metadata.sorted_tables
    async with test_db_manager.engine.begin() as conn:
        for table in reversed(tables):
            await conn.execute(text(f"TRUNCATE TABLE {table.name} RESTART IDENTITY CASCADE"))


@pytest.fixture(autouse=True)
def _monkeypatch_db_manager(monkeypatch: MonkeyPatch):
    monkeypatch.setattr("src.database.manager.db_manager", test_db_manager)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def _setup_database():
    await _truncate_all_tables()
    yield


@pytest.fixture(autouse=True)
def _manage_app_dependencies():
    yield
    app.dependency_overrides.clear()


@pytest_asyncio.fixture(autouse=True, scope="function")
async def _cleanup_database():
    yield
    await _truncate_all_tables()


@pytest_asyncio.fixture
async def session():
    async with test_db_manager.session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def ac():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
