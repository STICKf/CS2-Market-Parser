from collections.abc import AsyncGenerator
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from cs2_market_parser.api.dependencies import (
    get_items_service,
    get_price_history_service,
)
from cs2_market_parser.api.security import verify_api_key
from cs2_market_parser.main import app


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def mock_items_service() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def mock_history_service() -> AsyncMock:
    return AsyncMock()



@pytest.mark.asyncio
async def test_endpoints_require_api_key(async_client: AsyncClient) -> None:
    response_items = await async_client.post("/api/v1/items/sync_catalog")
    assert response_items.status_code in (401, 403)

    response_history = await async_client.post("/api/v1/price_history/sync_active")
    assert response_history.status_code in (401, 403)


@pytest.mark.asyncio
async def test_healthcheck_public(async_client: AsyncClient) -> None:
    """Healthcheck доступен без авторизации."""
    response = await async_client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}



@pytest.mark.asyncio
async def test_sync_catalog_success(
    async_client: AsyncClient,
    mock_items_service: AsyncMock,
) -> None:
    app.dependency_overrides[verify_api_key] = lambda: True
    app.dependency_overrides[get_items_service] = lambda: mock_items_service

    mock_items_service.sync_items.return_value = 150

    response = await async_client.post("/api/v1/items/sync_catalog")

    assert response.status_code == 200
    assert response.json() == {"status": "success"}
    mock_items_service.sync_items.assert_awaited_once()


@pytest.mark.asyncio
async def test_sync_catalog_error_handling(
    async_client: AsyncClient,
    mock_items_service: AsyncMock,
) -> None:
    app.dependency_overrides[verify_api_key] = lambda: True
    app.dependency_overrides[get_items_service] = lambda: mock_items_service

    mock_items_service.sync_items.side_effect = RuntimeError("API Timeout")

    response = await async_client.post("/api/v1/items/sync_catalog")

    assert response.status_code == 500
    assert "Failed! API Timeout" in response.json()["detail"]


@pytest.mark.asyncio
async def test_sync_active_price_history_success(
    async_client: AsyncClient,
    mock_items_service: AsyncMock,
    mock_history_service: AsyncMock,
) -> None:
    app.dependency_overrides[verify_api_key] = lambda: True
    app.dependency_overrides[get_items_service] = lambda: mock_items_service
    app.dependency_overrides[get_price_history_service] = lambda: mock_history_service

    mock_items_service.get_active_item_ids.return_value = [101, 102, 103]
    mock_history_service.sync_bulk_history.return_value = {"success": 3, "failed": 0}

    response = await async_client.post("/api/v1/price_history/sync_active")

    assert response.status_code == 200
    assert response.json() == {"success": 3, "failed": 0}


    mock_items_service.get_active_item_ids.assert_awaited_once()
    mock_history_service.sync_bulk_history.assert_awaited_once_with([101, 102, 103])


@pytest.mark.asyncio
async def test_search_items_endpoint_success(
    async_client: AsyncClient,
    mock_items_service: AsyncMock,
) -> None:
    app.dependency_overrides[verify_api_key] = lambda: "test-key"
    app.dependency_overrides[get_items_service] = lambda: mock_items_service

    mock_items_service.search_items.return_value = [
        SimpleNamespace(id=10, hash_name="AWP | Asiimov", is_active=True),
        SimpleNamespace(id=20, hash_name="AWP | Redline", is_active=False),
    ]

    response = await async_client.get("/api/v1/items/search", params={"q": "AWP", "limit": 10})

    assert response.status_code == 200
    assert response.json() == [
        {"id": 10, "hash_name": "AWP | Asiimov", "is_active": True},
        {"id": 20, "hash_name": "AWP | Redline", "is_active": False},
    ]
    mock_items_service.search_items.assert_awaited_once_with(query="AWP", limit=10)


@pytest.mark.asyncio
async def test_search_items_query_too_short_returns_422(
    async_client: AsyncClient,
    mock_items_service: AsyncMock,
) -> None:
    app.dependency_overrides[verify_api_key] = lambda: "test-key"
    app.dependency_overrides[get_items_service] = lambda: mock_items_service

    response = await async_client.get("/api/v1/items/search", params={"q": "A"})

    assert response.status_code == 422
    mock_items_service.search_items.assert_not_awaited()


@pytest.mark.asyncio
async def test_patch_item_active_status_success(
    async_client: AsyncClient,
    mock_items_service: AsyncMock,
) -> None:
    app.dependency_overrides[verify_api_key] = lambda: "test-key"
    app.dependency_overrides[get_items_service] = lambda: mock_items_service

    mock_items_service.update_active_status.return_value = SimpleNamespace(
        id=27444,
        hash_name="AWP | Asiimov",
        is_active=True,
    )

    response = await async_client.patch("/api/v1/items/27444", json={"is_active": True})

    assert response.status_code == 200
    assert response.json() == {
        "id": 27444,
        "hash_name": "AWP | Asiimov",
        "is_active": True,
    }
    mock_items_service.update_active_status.assert_awaited_once_with(
        item_id=27444,
        is_active=True,
    )


@pytest.mark.asyncio
async def test_patch_item_not_found_returns_404(
    async_client: AsyncClient,
    mock_items_service: AsyncMock,
) -> None:
    app.dependency_overrides[verify_api_key] = lambda: "test-key"
    app.dependency_overrides[get_items_service] = lambda: mock_items_service

    mock_items_service.update_active_status.return_value = None

    response = await async_client.patch("/api/v1/items/999999", json={"is_active": True})

    assert response.status_code == 404
    assert response.json()["detail"] == "Item with id=999999 not found!"