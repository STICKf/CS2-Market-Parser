from fastapi import APIRouter, Depends

from cs2_market_parser.api.dependencies import (
    get_items_service,
    get_price_history_service,
)
from cs2_market_parser.api.security import verify_api_key
from cs2_market_parser.services import ItemsService, PriceHistoryService

router = APIRouter(
    prefix="/price_history",
    tags=["price_history"],
    dependencies=[Depends(verify_api_key)]
)


@router.post("/sync_active")
async def sync_active(
    items_service: ItemsService = Depends(get_items_service),
    history_service: PriceHistoryService = Depends(get_price_history_service)
):
    active_item_ids = await items_service.get_active_item_ids()
    result = await history_service.sync_bulk_history(active_item_ids)
    return result