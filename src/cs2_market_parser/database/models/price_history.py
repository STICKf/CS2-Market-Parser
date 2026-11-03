from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from cs2_market_parser.database.base import Base

if TYPE_CHECKING:
    from cs2_market_parser.database import Item

    
class PriceHistory(Base):
    __tablename__ = "price_history"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE"),
        nullable=False
    )

    sold_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    price_rub: Mapped[Decimal] = mapped_column(
        Numeric(precision=11, scale=2),
        nullable=False
    )


    price_usd: Mapped[Decimal] = mapped_column(
        Numeric(precision=10, scale=3),
        nullable=False
    )

    price_eur: Mapped[Decimal] = mapped_column(
        Numeric(precision=10, scale=3),
        nullable=False
    )

    item: Mapped[Item] = relationship(back_populates="price_history")

    __table_args__ = (
        Index("ix_price_history_item_sold_at", "item_id", "sold_at"),
    )