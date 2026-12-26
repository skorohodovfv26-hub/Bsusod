# db/engine.py
"""Асинхронный движок и фабрика сессий."""
from collections.abc import AsyncIterator
from pathlib import Path
from sqlalchemy.ext.asyncio import (
    AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine,
)
from config.settings import settings


def _ensure_sqlite_dir(url: str) -> None:
    """Создаёт директорию для файла SQLite, если её нет."""
    if url.startswith("sqlite"):
        db_path = url.split("///")[-1]
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)


_ensure_sqlite_dir(settings.database_url)

engine: AsyncEngine = create_async_engine(settings.database_url, echo=False)

session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Генератор сессии для async with."""
    async with session_factory() as session:
        yield session


async def init_db() -> None:
    """Создаёт таблицы (dev; в prod - Alembic)."""
    from db.base import Base
    from models import register_models
    register_models()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)