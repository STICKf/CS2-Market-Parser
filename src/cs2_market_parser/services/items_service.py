
from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from cs2_market_parser.collector.client import MarketAPIClient
from cs2_market_parser.database.models.item import Item


class ItemsService:
    def __init__(self, session: AsyncSession, market_client: MarketAPIClient):
        self.session = session
        self.client = market_client

    async def sync_items(self) -> None:
        market_api_items = await self.client.get_items()

        # Подумать над реализацией: надо или нет, могут ли меняться id, 
        # если да то это бессмысленно

        # count_in_market = len(market_api_items)
        # count_in_database = await self.get_items_count()
        # if count_in_market > count_in_database:

        existing_ids = set(await self._get_all_item_ids())

        payload = [
            {
                **item.model_dump(),
                "is_active": False
            }
            for item in market_api_items
            if item.id not in existing_ids
        ]

        if payload:
            await self.session.execute(insert(Item), payload)
            await self.session.commit()
        else:
            await self.session.rollback()

    async def search_items(self, query: str, limit: int = 50) -> list[Item]:
        stmt = (
            select(Item)
            .where(Item.hash_name.ilike(f"%{query}%"))
            .order_by(Item.is_active.desc(), Item.hash_name.asc())
            .limit(limit)
        )
        result = await self.session.execute(statement=stmt)
        return result.scalars().all()

    async def update_active_status(self, item_id: int, is_active: bool) -> Item | None:
        stmt = select(Item).where(Item.id == item_id)
        result = await self.session.execute(statement=stmt)
        item = result.scalar_one_or_none()

        if item is None:
            return None

        item.is_active = is_active
        await self.session.commit()
        await self.session.refresh(item)
        return item

    async def get_items_count(self) -> int:
        stmt = (
            select(func.count(Item.id))
        )
        result = await self.session.execute(statement=stmt)
        return result.scalar() or 0

    async def get_active_item_ids(self) -> list[int]:
        stmt = (
            select(Item.id)
            .where(Item.is_active == True)
        )
        result = await self.session.execute(statement=stmt)
        return result.scalars().all()

    async def _get_all_item_ids(self) -> list[int]:
        stmt = (
            select(Item.id)
        )
        result = await self.session.execute(statement=stmt)
        return result.scalars().all()