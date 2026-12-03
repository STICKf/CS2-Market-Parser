from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cs2_market_parser.api.router import api_router
from cs2_market_parser.database.engine import async_engine

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    yield
    await async_engine.dispose()

app = FastAPI(
    title="CS2 Market Parser API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url=None,
    lifespan=lifespan,
)


app.include_router(api_router, prefix="/api/v1")