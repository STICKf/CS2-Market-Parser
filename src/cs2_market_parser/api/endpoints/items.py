from fastapi import APIRouter, Depends, HTTPException, status

from cs2_market_parser.services import ItemsService
from cs2_market_parser.api.dependencies import get_items_service
from cs2_market_parser.api.security import verify_api_key

router = APIRouter(
    prefix="/items",
    tags=["items"],
    dependencies=[Depends(verify_api_key)]
)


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
            detail=f"Failed! {str(e)}"
        )