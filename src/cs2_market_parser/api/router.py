# cs2_market_parser/api/router.py
from fastapi import APIRouter

from cs2_market_parser.api.endpoints import health, items, price_history


api_router = APIRouter()


api_router.include_router(health.router)

api_router.include_router(items.router)
api_router.include_router(price_history.router)