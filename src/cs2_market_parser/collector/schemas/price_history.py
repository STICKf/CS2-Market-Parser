from datetime import datetime
from decimal import Decimal
from typing import Annotated, NamedTuple

from pydantic import BaseModel, Field


class CurrenciesFloat(BaseModel):
    RUB: float
    USD: float
    EUR: float


class CurrenciesInt(BaseModel):
    RUB: int
    USD: int
    EUR: int


class HistoryRecord(NamedTuple):
    timestamp: datetime
    RUB: Annotated[Decimal, Field(max_digits=11, decimal_places=2)]
    USD: Annotated[Decimal, Field(max_digits=10, decimal_places=3)]
    EUR: Annotated[Decimal, Field(max_digits=10, decimal_places=3)]


class ItemData(BaseModel):
    id: int
    max: CurrenciesFloat
    min: CurrenciesFloat
    average: CurrenciesFloat
    average7d: CurrenciesFloat
    average30d: CurrenciesFloat
    sales7d: CurrenciesInt
    sales30d: CurrenciesInt
    history: list[HistoryRecord]


class PriceHistoryResponse(BaseModel):
    time: int
    data: ItemData