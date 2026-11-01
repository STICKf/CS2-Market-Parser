
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from cs2_market_parser.collector.client import MarketAPIClient
from cs2_market_parser.database.models.price_history import PriceHistory


class PriceHistoryService:
    def __init__(self, session: AsyncSession, market_client: MarketAPIClient):
        self.session = session
        self.client = market_client

    async def get_history(self, item_id: int) -> list[PriceHistory]:
        stmt = (
            select(PriceHistory)
            .where(PriceHistory.item_id == item_id)
            .order_by(PriceHistory.sold_at.desc())
        )
        result = await self.session.execute(statement=stmt)
        return result.scalars().all()

    # async def update_history_

    async def _get_last_record(self, item_id: int) -> PriceHistory | None:
        stmt = (
            select(PriceHistory)
            .where(PriceHistory.item_id == item_id)
            .order_by(PriceHistory.sold_at.desc())
            .limit(1)
        )
        result = await self.session.execute(statement=stmt)
        return result.scalars().one_or_none()