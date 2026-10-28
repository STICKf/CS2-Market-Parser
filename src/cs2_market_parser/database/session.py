from sqlalchemy.ext.asyncio import async_sessionmaker

from .engine import async_engine

async_session_pool = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False
)