
import asyncio

import httpx
from pydantic import ValidationError

from cs2_market_parser.collector.schemas import ItemsResponse, PriceHistoryResponse
from cs2_market_parser.collector.schemas.item import Item
from cs2_market_parser.collector.schemas.price_history import HistoryRecord


class CollectorClientError(Exception):
    pass


class MarketAPIClient:
    def __init__(self, base_url: str, max_concurrent):
        self._client = httpx.AsyncClient(
            base_url=base_url,
            timeout=30
        )
        self._semaphore = asyncio.Semaphore(max_concurrent)

    async def get_items(self) -> list[Item]:
        async with self._semaphore:
            try:
                response = await self._client.get("/dictionary/names.json")
                response.raise_for_status()
                parsed_data =  ItemsResponse.model_validate_json(response.content)
                return parsed_data.items
            except httpx.HTTPStatusError as e:
                raise CollectorClientError(f"Ошибка {e.response.status_code}!") from e
            
            except httpx.TimeoutException as e:
                raise CollectorClientError("Timeout!") from e
            
            except ValidationError as e:
                    raise CollectorClientError("Ошибка валидации данных! Возможно API схемы ответа изменились!") from e
                
            


    async def get_price_history(self, item_id: int) -> list[HistoryRecord]:
        async with self._semaphore:
            try:
                response = await self._client.get(f"/full-history/{item_id}.json")
                response.raise_for_status()
                parsed_data =  PriceHistoryResponse.model_validate_json(response.content)
                return parsed_data.data.history
            
            except httpx.HTTPStatusError as e:
                raise CollectorClientError(f"Ошибка {e.response.status_code}! Предмет id={item_id}") from e

            except httpx.TimeoutException as e:
                raise CollectorClientError("Timeout!") from e

            except ValidationError as e:
                raise CollectorClientError("Ошибка валидации данных! Возможно API схемы ответа изменились!") from e



    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.aclose()