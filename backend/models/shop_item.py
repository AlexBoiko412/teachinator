from sqlalchemy import String, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column
from core.database import Base

class ShopItem(Base):
    __tablename__ = "shop_items"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    price_sparks: Mapped[int] = mapped_column(Integer, nullable=False)
    item_type: Mapped[str] = mapped_column(String(50), nullable=False)

    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
