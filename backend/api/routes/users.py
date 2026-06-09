import logging
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_user
from core.database import get_db
from models.user import User
from schemas.user import UserResponse, DailyBonusResponse
from services.spark_service import SparkService

router = APIRouter(prefix="/users", tags=["users"])
spark_service = SparkService()
logger = logging.getLogger(__name__)

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/me/daily-bonus", response_model=DailyBonusResponse)
async def claim_daily_bonus(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    claimed, sparks = await spark_service.claim_daily_bonus(db, current_user.id)
    await db.commit()
    await db.refresh(current_user)
    return DailyBonusResponse(
        claimed=claimed,
        sparks_awarded=sparks,
        new_balance=current_user.spark_balance,
    )
