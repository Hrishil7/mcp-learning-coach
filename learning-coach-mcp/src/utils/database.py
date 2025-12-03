import os
import asyncpg
from contextlib import asynccontextmanager
from typing import Optional, Any

class DatabasePool:
    _pool: Optional[asyncpg.Pool] = None

    @classmethod
    async def get_pool(cls) -> asyncpg.Pool:
        if cls._pool is None:
            dsn = os.getenv("DATABASE_URL")
            if not dsn:
                raise ValueError("DATABASE_URL is not set")

            # Create pool
            cls._pool = await asyncpg.create_pool(
                dsn,
                min_size=1,
                max_size=10
            )
        return cls._pool

    @classmethod
    async def close(cls):
        if cls._pool:
            await cls._pool.close()
            cls._pool = None

    @classmethod
    async def fetch(cls, query: str, *args) -> list[asyncpg.Record]:
        pool = await cls.get_pool()
        async with pool.acquire() as conn:
            return await conn.fetch(query, *args)

    @classmethod
    async def fetchrow(cls, query: str, *args) -> Optional[asyncpg.Record]:
        pool = await cls.get_pool()
        async with pool.acquire() as conn:
            return await conn.fetchrow(query, *args)

    @classmethod
    async def execute(cls, query: str, *args) -> str:
        pool = await cls.get_pool()
        async with pool.acquire() as conn:
            return await conn.execute(query, *args)

    @classmethod
    async def fetchval(cls, query: str, *args) -> Any:
        pool = await cls.get_pool()
        async with pool.acquire() as conn:
            return await conn.fetchval(query, *args)

db = DatabasePool()
