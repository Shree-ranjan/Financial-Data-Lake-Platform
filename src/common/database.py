"""Database connection management and utilities."""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

import redis.asyncio as redis
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import settings

# SQLAlchemy setup
Base = declarative_base()
metadata = MetaData()

# Synchronous engine for migrations and initial setup
sync_engine = create_engine(
    settings.database.url,
    pool_size=settings.database.pool_size,
    max_overflow=settings.database.max_overflow,
    echo=settings.database.echo,
)

# Asynchronous engine for application use
async_engine = create_async_engine(
    settings.database.url.replace("postgresql://", "postgresql+asyncpg://"),
    pool_size=settings.database.pool_size,
    max_overflow=settings.database.max_overflow,
    echo=settings.database.echo,
)

# Session makers
AsyncSessionLocal = async_sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)

# Redis connection
redis_client: Optional[redis.Redis] = None


async def init_redis() -> redis.Redis:
    """Initialize Redis connection."""
    global redis_client
    if redis_client is None:
        redis_client = redis.from_url(
            settings.redis.url,
            max_connections=settings.redis.max_connections,
            socket_timeout=settings.redis.socket_timeout,
            decode_responses=True,
        )
    return redis_client


async def close_redis():
    """Close Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None


@asynccontextmanager
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    """Get Redis client."""
    client = await init_redis()
    try:
        yield client
    finally:
        # Don't close here as it's a shared connection
        pass


def get_sync_session():
    """Get synchronous database session."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


async def create_tables():
    """Create database tables."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables():
    """Drop database tables."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


class DatabaseManager:
    """Database connection manager."""
    
    def __init__(self):
        self.async_engine = async_engine
        self.sync_engine = sync_engine
        self.redis_client = None
    
    async def initialize(self):
        """Initialize database connections."""
        await create_tables()
        self.redis_client = await init_redis()
    
    async def close(self):
        """Close database connections."""
        await self.async_engine.dispose()
        if self.redis_client:
            await self.redis_client.close()
    
    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get database session context manager."""
        async with get_async_session() as session:
            yield session
    
    @asynccontextmanager
    async def redis(self) -> AsyncGenerator[redis.Redis, None]:
        """Get Redis client context manager."""
        async with get_redis() as client:
            yield client


# Global database manager instance
db_manager = DatabaseManager()