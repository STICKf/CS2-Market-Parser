from collections.abc import AsyncGenerator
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

from cs2_market_parser.database.base import Base
from cs2_market_parser.database.models.item import Item
from cs2_market_parser.schemas.item import Item as SchemaItem
from cs2_market_parser.services import ItemsService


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
    client = AsyncMock()
    return client


@pytest.fixture
def items_service(db_session: AsyncSession, mock_market_client: AsyncMock) -> ItemsService:
    return ItemsService(session=db_session, market_client=mock_market_client)


@pytest.mark.asyncio
async def test_sync_items_inserts_new_and_skips_existing(
    items_service: ItemsService,
    db_session: AsyncSession,
    mock_market_client: AsyncMock,
) -> None:

    existing_item = Item(id=1, hash_name="AK-47 | Redline", is_active=True)
    db_session.add(existing_item)
    await db_session.commit()


    mock_market_client.get_items.return_value = [
        SchemaItem(id=1, hash_name="AK-47 | Redline"),
        SchemaItem(id=2, hash_name="AWP | Asiimov"),
        SchemaItem(id=3, hash_name="M4A4 | Howl"),
    ]

    
    await items_service.sync_items()

    stmt = select(Item).order_by(Item.id)
    result = await db_session.scalars(stmt)
    all_items = list(result.all())

    assert len(all_items) == 3

    assert all_items[0].id == 1
    assert all_items[0].hash_name == "AK-47 | Redline"
    assert all_items[0].is_active is True

    assert all_items[1].id == 2
    assert all_items[1].hash_name == "AWP | Asiimov"
    assert all_items[1].is_active is False

    assert all_items[2].id == 3
    assert all_items[2].hash_name == "M4A4 | Howl"
    assert all_items[2].is_active is False


@pytest.mark.asyncio
async def test_sync_items_no_changes_when_database_is_up_to_date(
    items_service: ItemsService,
    db_session: AsyncSession,
    mock_market_client: AsyncMock,
) -> None:
    """Проверяем, что если все скины уже есть, база не меняется."""

    item = Item(id=10, hash_name="Desert Eagle | Blaze", is_active=False)
    db_session.add(item)
    await db_session.commit()

    mock_market_client.get_items.return_value = [
        SchemaItem(id=10, hash_name="Desert Eagle | Blaze"),
    ]

    await items_service.sync_items()

    result = await db_session.scalars(select(Item))
    items = list(result.all())

    assert len(items) == 1
    assert items[0].id == 10