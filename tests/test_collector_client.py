from datetime import UTC, datetime
from decimal import Decimal

import httpx
import pytest
import pytest_asyncio
from respx import MockRouter

from cs2_market_parser.collector import MarketAPIClient
from cs2_market_parser.collector.client import CollectorClientError
from cs2_market_parser.collector.schemas.item import Item
from cs2_market_parser.config import settings


@pytest_asyncio.fixture
async def market_client():
    async with MarketAPIClient(base_url=settings.API_BASE_URL, max_concurrent=settings.COLLECTOR_CONCURRENCY) as client:
        yield client

# Тесты get_items()

@pytest.mark.asyncio
async def test_get_items_valid(market_client: MarketAPIClient, respx_mock: MockRouter):
    valid_json_payload = """
    {
        "success": true,
        "time": 1793357161,
        "items": [
            {
                "id": "628235",
                "hash_name": "#CSGO_crate_musickit_masterminds2_capsule"
            },
            {
                "id": "628203",
                "hash_name": "#CSGO_crate_musickit_masterminds2_stattrak_capsule"
            }
        ]
    }
    """

    respx_mock.get("https://market.csgo.com/api/v2/dictionary/names.json").mock(
        return_value=httpx.Response(200, content=valid_json_payload)
    )

    response = await market_client.get_items()
    item = response[0]
    
    assert isinstance(item, Item)
    assert item.id == 628235
    assert len(response) == 2


@pytest.mark.asyncio
async def test_get_items_http_status_error(market_client: MarketAPIClient, respx_mock: MockRouter):
    respx_mock.get("https://market.csgo.com/api/v2/dictionary/names.json").mock(
        return_value=httpx.Response(500)
    )

    with pytest.raises(CollectorClientError) as e:
        await market_client.get_items()

    assert "Ошибка 500!" in str(e.value)


@pytest.mark.asyncio
async def test_get_items_timeout_error(market_client: MarketAPIClient, respx_mock: MockRouter):
    respx_mock.get("https://market.csgo.com/api/v2/dictionary/names.json").mock(
        side_effect=httpx.TimeoutException("Connection timed out")
    )

    with pytest.raises(CollectorClientError) as e:
        await market_client.get_items()

    assert "Timeout!" in str(e.value)


@pytest.mark.asyncio
async def test_get_items_validation_error(market_client: MarketAPIClient, respx_mock: MockRouter):
    invalid_json_payload = """
    {
        "success": true,
        "time": 1793357161,
        "items": "string"
    }
    """

    respx_mock.get("https://market.csgo.com/api/v2/dictionary/names.json").mock(
        return_value=httpx.Response(200, content=invalid_json_payload)
    )

    with pytest.raises(CollectorClientError) as e:
        await market_client.get_items()

    assert "Ошибка валидации данных!" in str(e.value)


# Тесты get_price_history

@pytest.mark.asyncio
async def test_get_price_history_valid(market_client: MarketAPIClient, respx_mock: MockRouter):
    valid_json_payload = """
    {
      "time": 1793341319,
      "data": {
        "id": 272444,
        "max": {"RUB": 1488888, "USD": 17882.934, "EUR": 16254.905},
        "min": {"RUB": 990.2, "USD": 11.61, "EUR": 10.47},
        "average": {"RUB": 1106272.41, "USD": 13097.92, "EUR": 11824.47},
        "average7d": {"RUB": 604662.38, "USD": 7167.44, "EUR": 6486.8},
        "average30d": {"RUB": 767987.89, "USD": 9091.2, "EUR": 8224.2},
        "sales7d": {"RUB": 3, "USD": 3, "EUR": 3},
        "sales30d": {"RUB": 6, "USD": 6, "EUR": 6},
        "history": [
          [1793287837, 990.2, 11.61, 10.47],
          [1793215553, 996981.24, 11689.605, 10541.09],
          [1792873811, 816015.71, 9801.11, 8908.836],
          [1792601330, 999999, 12010.921, 10917.47],
          [1791141664, 867837.96, 10175.4, 9175.658]
        ]
      }
    }
    """

    respx_mock.get("https://market.csgo.com/api/v2/full-history/272444.json").mock(
        return_value=httpx.Response(200, content=valid_json_payload)
    )

    records = await market_client.get_price_history(item_id=272444)
    record = records[0]
    
    assert record.timestamp == datetime.fromtimestamp(1793287837, tz=UTC)
    assert records[0].RUB == Decimal("990.2")
    assert len(records) == 5


@pytest.mark.asyncio
async def test_get_price_history_http_status_error(market_client: MarketAPIClient, respx_mock: MockRouter):
    respx_mock.get("https://market.csgo.com/api/v2/full-history/99999999.json").mock(
        return_value=httpx.Response(404)
    )

    with pytest.raises(CollectorClientError) as e:
        await market_client.get_price_history(item_id=99999999)

    assert "Ошибка 404!" in str(e.value)


@pytest.mark.asyncio
async def test_get_price_history_timeout_error(market_client: MarketAPIClient, respx_mock: MockRouter):
    respx_mock.get("https://market.csgo.com/api/v2/full-history/272444.json").mock(
        side_effect=httpx.TimeoutException("Connection timed out")
    )

    with pytest.raises(CollectorClientError) as e:
        await market_client.get_price_history(item_id=272444)

    assert "Timeout!" in str(e.value)


@pytest.mark.asyncio
async def test_get_price_history_validation_error(market_client: MarketAPIClient, respx_mock: MockRouter):
    invalid_json_payload = """
    {
      "time": 1793341319,
      "data": "string"
    """

    respx_mock.get("https://market.csgo.com/api/v2/full-history/272444.json").mock(
        return_value=httpx.Response(200, content=invalid_json_payload)
    )

    with pytest.raises(CollectorClientError) as e:
        await market_client.get_price_history(item_id=272444)

    assert "Ошибка валидации данных!" in str(e.value)

