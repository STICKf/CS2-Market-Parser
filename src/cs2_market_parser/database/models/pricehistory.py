from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from cs2_market_parser.database.base import Base

if TYPE_CHECKING:
    from cs2_market_parser.database import Item

    
class PriceHistory(Base):
    __tablename__ = "price_history"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE"),
        nullable=False
    )

    sold_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    # api csgo market отдает цены в рублях с точностью
    # до копеек (2 цифры после запятой)
    price_rub: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    # api csgo market отдает цены в долларах/евро с точностью
    # до 1/10 цента (3 цифры после запятой)
    price_usd: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    price_eur: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    item: Mapped[Item] = relationship(back_populates="price_history")

    __table_args__ = (
        Index("ix_price_history_item_sold_at", "item_id", "sold_at"),
    )