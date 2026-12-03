from fastapi import APIRouter, Depends, HTTPException, Query, status

from cs2_market_parser.api.dependencies import get_items_service
from cs2_market_parser.api.schemas import ItemActiveUpdate, ItemResponse
from cs2_market_parser.api.security import verify_api_key
from cs2_market_parser.services import ItemsService

router = APIRouter(
    prefix="/items",
    tags=["items"],
    dependencies=[Depends(verify_api_key)]
)


@router.get("/search", response_model=list[ItemResponse])
async def search_items(
    q: str = Query(..., min_length=2, max_length=100, description="Часть названия скина"),
    limit: int = Query(default=50, ge=1, le=100),
    service: ItemsService = Depends(get_items_service)
) -> list[ItemResponse]:
    return await service.search_items(query=q, limit=limit)

@router.patch("/{item_id}", response_model=ItemResponse)
async def set_item_status(
    item_id: int,
    payload: ItemActiveUpdate,
    service: ItemsService = Depends(get_items_service)
):
    item = await service.update_active_status(item_id=item_id, is_active=payload.is_active)

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with id={item_id} not found!"
        )

    return item

@router.post("/sync_catalog")
async def sync_catalog(
    service: ItemsService = Depends(get_items_service)
):
    try:
        await service.sync_items()
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed! {e!s}"
        )