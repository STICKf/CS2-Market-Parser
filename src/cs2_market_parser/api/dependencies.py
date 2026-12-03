from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from cs2_market_parser.collector.client import MarketAPIClient
from cs2_market_parser.config import settings
from cs2_market_parser.database.session import async_session_pool
from cs2_market_parser.services import ItemsService, PriceHistoryService


async def get_db():
    async with async_session_pool() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_client():
    async with MarketAPIClient(
        base_url=settings.API_BASE_URL,
        max_concurrent=settings.COLLECTOR_CONCURRENCY
    ) as client:
        yield client


async def get_items_service(
    session: AsyncSession = Depends(get_db),
    market_client: MarketAPIClient = Depends(get_client)
) -> ItemsService:
    return ItemsService(session=session, market_client=market_client)


async def get_price_history_service(
    session: AsyncSession = Depends(get_db),
    market_client: MarketAPIClient = Depends(get_client)
) -> PriceHistoryService:
    return PriceHistoryService(session=session, market_client=market_client)