from unittest.mock import AsyncMock

import pytest

from cs2_market_parser.collector.schemas.item import Item
from cs2_market_parser.services import ItemsService


@pytest.fixture
def mock_market_client():
    client = AsyncMock()
    return client


@pytest.fixture
def mock_session():
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.scalars = AsyncMock()
    return session


@pytest.fixture
def items_service(mock_session, mock_market_client):
    return ItemsService(session=mock_session, market_client=mock_market_client)


@pytest.mark.asyncio
async def test_sync_items_inserts_items(
    items_service: ItemsService, 
    mock_session: AsyncMock, 
    mock_market_client:AsyncMock, 
    monkeypatch: pytest.MonkeyPatch):

    mock_market_client.get_items.return_value = [
        Item(id=1, hash_name="AK-47 | Redline"),
        Item(id=2, hash_name="AWP | Asiimov"),
        Item(id=3, hash_name="M4A4 | Howl"),
    ]

    monkeypatch.setattr(items_service, "_get_all_item_ids", AsyncMock(return_value={1, 2}))

    await items_service.sync_items()

    assert mock_session.execute.await_count == 1
    assert mock_session.commit.await_count == 1
    assert mock_session.rollback.await_count == 0

    _, payload = mock_session.execute.call_args.args

    assert len(payload) == 1
    assert payload[0]["id"] == 3
    assert payload[0]["hash_name"] == "M4A4 | Howl"
    assert payload[0]["is_active"] is False


@pytest.mark.asyncio
async def test_sync_items_does_nothing_when_no_new_items(items_service, mock_session, mock_market_client, monkeypatch):
    mock_market_client.get_items.return_value = [
        Item(id=1, hash_name="AK-47 | Redline")
    ]
    monkeypatch.setattr(items_service, "_get_all_item_ids", AsyncMock(return_value={1}))

    await items_service.sync_items()

    assert mock_session.execute.await_count == 0
    assert mock_session.commit.await_count == 0
    assert mock_session.rollback.await_count == 1


@pytest.mark.asyncio
async def test_sync_items_with_empty_api_response(items_service, mock_session, mock_market_client, monkeypatch):
    mock_market_client.get_items.return_value = []
    monkeypatch.setattr(items_service, "_get_all_item_ids", AsyncMock(return_value={1, 2, 3}))

    await items_service.sync_items()

    assert mock_session.execute.await_count == 0
    assert mock_session.commit.await_count == 0
    assert mock_session.rollback.await_count == 1