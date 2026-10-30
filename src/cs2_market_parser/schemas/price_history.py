from typing import NamedTuple

from pydantic import BaseModel


class CurrenciesFloat(BaseModel):
    RUB: float
    USD: float
    EUR: float


class CurrenciesInt(BaseModel):
    RUB: int
    USD: int
    EUR: int


class HistoryRecord(NamedTuple):
    timestamp: int
    RUB: float
    USD: float
    EUR: float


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