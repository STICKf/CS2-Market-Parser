from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from cs2_market_parser.main import app
from cs2_market_parser.api.dependencies import get_items_service, get_price_history_service
from cs2_market_parser.api.security import verify_api_key


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Асинхронный HTTP-клиент, работающий напрямую с ASGI-приложением без поднятия сокета."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    # Очищаем переопределения после завершения каждого теста
    app.dependency_overrides.clear()


@pytest.fixture
def mock_items_service() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def mock_history_service() -> AsyncMock:
    return AsyncMock()


# --- ТЕСТЫ БЕЗОПАСНОСТИ ---

@pytest.mark.asyncio
async def test_endpoints_require_api_key(async_client: AsyncClient) -> None:
    """Запросы без валидного API-ключа отклоняются со статусом 401 или 403."""
    # Запрос без заголовка
    response_items = await async_client.post("/api/v1/items/sync_catalog")
    assert response_items.status_code in (401, 403)

    response_history = await async_client.get("/api/v1/price_history/sync_active")
    assert response_history.status_code in (401, 403)


@pytest.mark.asyncio
async def test_healthcheck_public(async_client: AsyncClient) -> None:
    """Healthcheck доступен без авторизации."""
    response = await async_client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --- ТЕСТЫ СЕРВИСА ITEMS ---

@pytest.mark.asyncio
async def test_sync_catalog_success(
    async_client: AsyncClient,
    mock_items_service: AsyncMock,
) -> None:
    """Успешный вызов sync_items возвращает 200 и статус success."""
    # Переопределяем зависимости: отключаем проверку ключа и подменяем сервис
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
    """Исключение в сервисе корректно перехватывается и возвращает 500."""
    app.dependency_overrides[verify_api_key] = lambda: True
    app.dependency_overrides[get_items_service] = lambda: mock_items_service

    mock_items_service.sync_items.side_effect = RuntimeError("API Timeout")

    response = await async_client.post("/api/v1/items/sync_catalog")

    assert response.status_code == 500
    assert "Failed! API Timeout" in response.json()["detail"]


# --- ТЕСТЫ СЕРВИСА PRICE_HISTORY ---

@pytest.mark.asyncio
async def test_sync_active_price_history_success(
    async_client: AsyncClient,
    mock_items_service: AsyncMock,
    mock_history_service: AsyncMock,
) -> None:
    """
    Проверяет координацию:
    1. Получение ID активных предметов из items_service.
    2. Передача этих ID в sync_bulk_history history_service.
    """
    app.dependency_overrides[verify_api_key] = lambda: True
    app.dependency_overrides[get_items_service] = lambda: mock_items_service
    app.dependency_overrides[get_price_history_service] = lambda: mock_history_service

    mock_items_service.get_active_item_ids.return_value = [101, 102, 103]
    mock_history_service.sync_bulk_history.return_value = {"success": 3, "failed": 0}

    # Если эндпоинт объявлен как GET:
    response = await async_client.get("/api/v1/price_history/sync_active")

    assert response.status_code == 200
    assert response.json() == {"success": 3, "failed": 0}

    # Проверяем, что сервисы вызваны с правильными аргументами
    mock_items_service.get_active_item_ids.assert_awaited_once()
    mock_history_service.sync_bulk_history.assert_awaited_once_with([101, 102, 103])