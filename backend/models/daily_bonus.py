import uuid
from datetime import date
from sqlalchemy import String, Date, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from core.database import Base

class DailyBonus(Base):
    __tablename__ = "daily_bonuses"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    bonus_date: Mapped[date] = mapped_column(Date, nullable=False)
    claimed: Mapped[bool] = mapped_column(Boolean, default=False)
