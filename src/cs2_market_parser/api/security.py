import secrets
from fastapi import Depends, Security, HTTPException, status
from fastapi.security import APIKeyHeader

from cs2_market_parser.config import settings

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)

async def verify_api_key(api_key = Security(API_KEY_HEADER)) -> str:
    if not api_key or not secrets.compare_digest(api_key, settings.API_SECRET_KEY):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing API Key"
        )
    return api_key