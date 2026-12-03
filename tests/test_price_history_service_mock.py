from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from cs2_market_parser.collector.schemas.price_history import HistoryRecord
from cs2_market_parser.database import PriceHistory
from cs2_market_parser.services import PriceHistoryService


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    return session


@pytest.fixture
def mock_market_client() -> AsyncMock:
    client = AsyncMock()
    return client


@pytest.fixture
def history_service(mock_session: AsyncMock, mock_market_client: AsyncMock) -> PriceHistoryService:
    return PriceHistoryService(session=mock_session, market_client=mock_market_client)


@pytest.mark.asyncio
async def test_sync_history_empty_db_inserts_all(
    history_service: PriceHistoryService,
    mock_session: AsyncMock,
    mock_market_client: AsyncMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw_api_data = [
        HistoryRecord(timestamp=1793059953, RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006")),
        HistoryRecord(timestamp=1793059924, RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006")),
        HistoryRecord(timestamp=1793059898, RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006")),
        HistoryRecord(timestamp=1792922797, RUB=Decimal("0.55"), USD=Decimal("0.008"), EUR=Decimal("0.007"))
    ]
    mock_market_client.get_price_history.return_value = raw_api_data
    monkeypatch.setattr(history_service, "_get_last_record", AsyncMock(return_value=None))

    await history_service.sync_history(item_id=27444)

    assert mock_session.execute.await_count == 1
    assert mock_session.commit.await_count == 1

    _, payload = mock_session.execute.call_args.args

    assert len(payload) == 4
    assert payload[0]["sold_at"] == 1793059953
    assert payload[0]["price_rub"] == Decimal("0.5")
    assert payload[0]["item_id"] == 27444
    assert isinstance(payload[0]["price_rub"], Decimal)


@pytest.mark.asyncio
async def test_sync_history_boundary_duplicate_handling(
    history_service: PriceHistoryService,
    mock_session: AsyncMock,
    mock_market_client: AsyncMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    boundary_ts = 1793059924

    raw_api_data = [
        HistoryRecord(timestamp=1793059953, RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006")),
        HistoryRecord(timestamp=boundary_ts, RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006")),
        HistoryRecord(timestamp=boundary_ts, RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006")),
        HistoryRecord(timestamp=1792922797, RUB=Decimal("0.55"), USD=Decimal("0.008"), EUR=Decimal("0.007"))
    ]
    mock_market_client.get_price_history.return_value = raw_api_data

    last_db_record = PriceHistory(
        id=2,
        item_id=27444,
        sold_at=boundary_ts,
        price_rub=Decimal("0.5"), 
        price_usd=Decimal("0.007"), 
        price_eur=Decimal("0.006")
    )

    monkeypatch.setattr(history_service, "_get_last_record", AsyncMock(return_value=last_db_record))
    monkeypatch.setattr(
        history_service,
        "_get_records_at_timestamp",
        AsyncMock(return_value=[last_db_record]),
    )

    await history_service.sync_history(item_id=27444)

    assert mock_session.execute.await_count == 1
    assert mock_session.commit.await_count == 1

    _, payload = mock_session.execute.call_args.args
    assert len(payload) == 2
    assert payload[0]["sold_at"] == 1793059953
    assert payload[1]["sold_at"] == boundary_ts


@pytest.mark.asyncio
async def test_sync_history_no_new_records_skips_insert(
    history_service: PriceHistoryService,
    mock_session: AsyncMock,
    mock_market_client: AsyncMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    boundary_ts = 1793059924
    
    raw_api_data = [
        HistoryRecord(timestamp=boundary_ts, RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006"))
    ]
    mock_market_client.get_price_history.return_value = raw_api_data
    
    last_db_record = PriceHistory(
        id=1,
        item_id=27444,
        sold_at=boundary_ts,
        price_rub=Decimal("0.5"), 
        price_usd=Decimal("0.007"), 
        price_eur=Decimal("0.006")
    )

    monkeypatch.setattr(history_service, "_get_last_record", AsyncMock(return_value=last_db_record))
    monkeypatch.setattr(
        history_service,
        "_get_records_at_timestamp",
        AsyncMock(return_value=[last_db_record]),
    )

    await history_service.sync_history(item_id=27444)

    assert mock_session.execute.await_count == 0
    assert mock_session.commit.await_count == 0
