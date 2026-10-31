from collections.abc import AsyncGenerator
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from cs2_market_parser.database.engine import async_engine


@pytest_asyncio.fixture
async def db_connection()-> AsyncGenerator[AsyncConnection, Any, None]:
    async with async_engine.connect() as connection:
        yield connection


@pytest.mark.asyncio
async def test_db_connection(db_connection: AsyncGenerator[AsyncConnection, Any, None]) -> None:
    result = await db_connection.execute(
        text("SELECT 1")
    )

    assert result.scalar_one() == 1