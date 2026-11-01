from unittest.mock import AsyncMock
import pytest


from cs2_market_parser.services import ItemsService
from cs2_market_parser.schemas.item import Item


@pytest.fixture
def mock_api_client():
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
def items_service(mock_session, mock_api_client):
    return ItemsService(session=mock_session, api_client=mock_api_client)


@pytest.mark.asyncio
async def test_sync_items_inserts_items(
    items_service: ItemsService, 
    mock_session, 
    mock_api_client, 
    monkeypatch):

    mock_api_client.get_items.return_value = [
        Item(id=1, hash_name="AK-47 | Redline"),
        Item(id=2, hash_name="AWP | Asiimov"),
        Item(id=3, hash_name="M4A4 | Howl"),
    ]

    monkeypatch.setattr(items_service, "_get_all_item_ids", AsyncMock(return_value={1, 2}))

    await items_service.sync_items()

    assert mock_session.execute.await_count == 1
    assert mock_session.commit.await_count == 1
    assert mock_session.rollback.await_count == 0

    stmt = mock_session.execute.call_args.args[0]

    inserted_payload = stmt._multi_values[0]

    raw_row = stmt._multi_values[0][0]
    inserted_row = {
        (col.name if hasattr(col, "name") else col): val 
        for col, val in raw_row.items()
    }


    assert len(inserted_payload) == 1
    assert inserted_row["id"] == 3
    assert inserted_row["hash_name"] == "M4A4 | Howl"
    assert inserted_row["is_active"] is False


@pytest.mark.asyncio
async def test_sync_items_does_nothing_when_no_new_items(items_service, mock_session, mock_api_client, monkeypatch):
    mock_api_client.get_items.return_value = [
        Item(id=1, hash_name="AK-47 | Redline")
    ]
    monkeypatch.setattr(items_service, "_get_all_item_ids", AsyncMock(return_value={1}))

    await items_service.sync_items()

    assert mock_session.execute.await_count == 0
    assert mock_session.commit.await_count == 0
    assert mock_session.rollback.await_count == 1


@pytest.mark.asyncio
async def test_sync_items_with_empty_api_response(items_service, mock_session, mock_api_client, monkeypatch):
    mock_api_client.get_items.return_value = []
    monkeypatch.setattr(items_service, "_get_all_item_ids", AsyncMock(return_value={1, 2, 3}))

    await items_service.sync_items()

    assert mock_session.execute.await_count == 0
    assert mock_session.commit.await_count == 0
    assert mock_session.rollback.await_count == 1