from collections.abc import AsyncGenerator
from datetime import datetime
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from cs2_market_parser.collector.schemas.price_history import HistoryRecord
from cs2_market_parser.database.base import Base
from cs2_market_parser.database.models.price_history import PriceHistory
from cs2_market_parser.services import PriceHistoryService


@pytest_asyncio.fixture
async def async_engine() -> AsyncGenerator[AsyncEngine]:
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(async_engine: AsyncEngine) -> AsyncGenerator[AsyncSession]:
    session_factory = async_sessionmaker(
        bind=async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with session_factory() as session:
        yield session


@pytest.fixture
def mock_market_client() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def history_service(db_session: AsyncSession, mock_market_client: AsyncMock) -> PriceHistoryService:
    return PriceHistoryService(session=db_session, market_client=mock_market_client)


@pytest.mark.asyncio
async def test_integration_sync_history_with_real_db(
    history_service: PriceHistoryService,
    db_session: AsyncSession,
    mock_market_client: AsyncMock,
) -> None:
    item_id = 27444
    boundary_ts = datetime.fromtimestamp(1793059924)
    
    raw_api_data = [
            HistoryRecord(timestamp=datetime.fromtimestamp(1793059953), RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006")),
            HistoryRecord(timestamp=boundary_ts, RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006")),
            HistoryRecord(timestamp=boundary_ts, RUB=Decimal("0.5"), USD=Decimal("0.007"), EUR=Decimal("0.006")),
            HistoryRecord(timestamp=datetime.fromtimestamp(1792922797), RUB=Decimal("0.55"), USD=Decimal("0.008"), EUR=Decimal("0.007"))
        ]
    mock_market_client.get_price_history.return_value = raw_api_data

    db_session.add(
        PriceHistory(
            item_id=27444,
            sold_at=datetime.fromtimestamp(1792922797),
            price_rub=Decimal("0.55"), 
            price_usd=Decimal("0.008"), 
            price_eur=Decimal("0.007")
        )
    )
    await db_session.commit()

    await history_service.sync_history(item_id=item_id)
 

    stmt = (
        select(PriceHistory)
        .where(PriceHistory.item_id == item_id)
        .order_by(PriceHistory.sold_at.desc())
    )
    records = list((await db_session.scalars(stmt)).all())


    assert len(records) == 4