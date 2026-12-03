from sqlalchemy.ext.asyncio import create_async_engine

from ..config import settings

async_engine = create_async_engine(
    url=settings.DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_recycle=300,
)