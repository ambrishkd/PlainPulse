from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


class Base(DeclarativeBase):
    pass


def _build_engine_kwargs() -> dict[str, Any]:
    url = settings.async_database_url
    if url.startswith("sqlite"):
        return {}

    connect_args: dict[str, Any] = {"statement_cache_size": 0}
    if settings.async_database_ssl:
        connect_args["ssl"] = "require"

    return {
        "pool_size": 5,
        "max_overflow": 5,
        "pool_pre_ping": True,
        "pool_recycle": 300,
        "connect_args": connect_args,
    }


engine = create_async_engine(settings.async_database_url, **_build_engine_kwargs())
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session
