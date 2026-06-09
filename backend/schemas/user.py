from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional

class UserResponse(BaseModel):
    id: str
    email: Optional[str] = None
    username: Optional[str] = None
    spark_balance: int
    streak_days: int
    last_login: Optional[date] = None
    owned_items: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}

class DailyBonusResponse(BaseModel):
    claimed: bool
    sparks_awarded: int
    new_balance: int
