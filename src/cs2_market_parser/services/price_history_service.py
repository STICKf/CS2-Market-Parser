
import asyncio
from collections import Counter

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from cs2_market_parser.collector.client import MarketAPIClient
from cs2_market_parser.collector.schemas.price_history import HistoryRecord
from cs2_market_parser.database.models.price_history import PriceHistory


class PriceHistoryService:
    def __init__(self, session: AsyncSession, market_client: MarketAPIClient):
        self.session = session
        self.client = market_client

    async def sync_bulk_history(self, item_ids: list[int], delay: float = 0.5):
        success_count = 0
        failed_count = 0
        for id in item_ids:
            try:
                await self.sync_history(item_id=id)
                success_count += 1
            except Exception:
                await self.session.rollback()
                failed_count += 1
            finally:
                self.session.expunge_all()

            if delay > 0:
                await asyncio.sleep(delay=delay)

        return {
            "success": success_count, 
            "failed": failed_count
        }

    async def sync_history(self, item_id: int) -> None:
        market_api_history_records = await self.client.get_price_history(item_id=item_id)
        if not market_api_history_records:
            return

        last_record = await self._get_last_record(item_id=item_id)
        if last_record is None:
            return await self._insert_bulk(item_id=item_id,records=market_api_history_records)

        boundary_records = await self._get_records_at_timestamp(item_id=item_id, sold_at=last_record.sold_at)

        last_record_counter = Counter(
            (r.price_rub, r.price_usd, r.price_eur)
            for r in boundary_records
        )

        new_records = []

        for record in market_api_history_records:

            if record.timestamp > last_record.sold_at:
                new_records.append(record)

            elif record.timestamp == last_record.sold_at:
                if last_record_counter[(record.RUB, record.USD, record.EUR)] > 0:
                    last_record_counter[(record.RUB, record.USD, record.EUR)] -= 1
                else:
                    new_records.append(record)

            else:
                break

        if new_records:
            return await self._insert_bulk(item_id=item_id, records=new_records)

    async def get_history(self, item_id: int) -> list[PriceHistory]:
        stmt = (
            select(PriceHistory)
            .where(PriceHistory.item_id == item_id)
            .order_by(PriceHistory.sold_at.desc())
        )
        result = await self.session.execute(statement=stmt)
        return result.scalars().all()

    async def _get_last_record(self, item_id: int) -> PriceHistory | None:
        stmt = (
            select(PriceHistory)
            .where(PriceHistory.item_id == item_id)
            .order_by(PriceHistory.sold_at.desc())
            .limit(1)
        )
        result = await self.session.execute(statement=stmt)
        return result.scalars().one_or_none()

    async def _get_records_at_timestamp(self, item_id: int, sold_at: int) -> list[PriceHistory]:
        stmt = (
            select(PriceHistory)
            .where(
                PriceHistory.item_id == item_id,
                PriceHistory.sold_at == sold_at
            )
        )
        result = await self.session.execute(statement=stmt)
        return result.scalars().all()

    async def _insert_bulk(self, item_id: int, records: list[HistoryRecord]) -> None:
        payload = [
            {
                "item_id": item_id,
                "sold_at": record.timestamp,
                "price_rub": record.RUB,
                "price_usd": record.USD,
                "price_eur": record.EUR
            }
            for record in records
        ]
        await self.session.execute(insert(PriceHistory), payload)
        await self.session.commit()