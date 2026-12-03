from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from cs2_market_parser.collector.schemas.item import Item, ItemsResponse
from cs2_market_parser.collector.schemas.price_history import (
    HistoryRecord,
    PriceHistoryResponse,
)


@pytest.fixture
def valid_price_history_json_payload() -> str:
    return """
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

def test_price_history_valid_json(valid_price_history_json_payload):
    response = PriceHistoryResponse.model_validate_json(valid_price_history_json_payload)

    assert response.time == 1793341319
    assert response.data.id == 272444
    assert response.data.max.RUB == 1488888.0
    assert len(response.data.history) == 5
    assert response.data.history[0].timestamp == datetime.fromtimestamp(1793287837, tz=UTC)
    assert response.data.history[0].RUB == Decimal("990.2")

def test_history_record_types(valid_price_history_json_payload):
    response = PriceHistoryResponse.model_validate_json(valid_price_history_json_payload)
    record = response.data.history[0]

    assert isinstance(record, HistoryRecord)
    assert isinstance(record.timestamp, datetime)
    assert isinstance(record.RUB, Decimal)

def test_price_history_invalid_json():
    invalid_json_payload = """
    {
        "timestamp": 1793341319
    }
    """
    with pytest.raises(ValidationError):
        PriceHistoryResponse.model_validate_json(invalid_json_payload)

def test_price_history_invalid_max_currency_type():
    invalid_json_payload = """
    {
      "time": 1793341319,
      "data": {
        "id": 272444,
        "max": {"RUB": "1488.8т.р", "USD": 17882.934, "EUR": 16254.905},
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
    with pytest.raises(ValidationError):
        PriceHistoryResponse.model_validate_json(invalid_json_payload)


@pytest.fixture
def valid_items_json_payload() -> str:
    return """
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

def test_items_valid_json(valid_items_json_payload):
    response = ItemsResponse.model_validate_json(valid_items_json_payload)

    assert response.success
    assert response.time == 1793357161
    assert len(response.items) == 2
    assert response.items[0].id == 628235

def test_items_types(valid_items_json_payload):
    response = ItemsResponse.model_validate_json(valid_items_json_payload)
    item = response.items[0]

    assert isinstance(item, Item)
    assert isinstance(item.id, int)
    assert isinstance(item.hash_name, str)


def test_item_invalid_json():
    invalid_json_payload = """
    {
        "success": true
    }
    """
    with pytest.raises(ValidationError):
        ItemsResponse.model_validate_json(invalid_json_payload)

def test_item_invalid_id_type():
    invalid_json_payload = """
    {
        "success": true,
        "time": 1793357161,
        "items": [
            {
            "id": "None",
            "hash_name": "#CSGO_crate_musickit_masterminds2_capsule"
            },
            {
            "id": "628203",
            "hash_name": "#CSGO_crate_musickit_masterminds2_stattrak_capsule"
            }
        ]
    }
    """
    with pytest.raises(ValidationError):
            ItemsResponse.model_validate_json(invalid_json_payload)