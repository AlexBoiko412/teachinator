import logging
from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.user import User
from models.daily_bonus import DailyBonus
from models.session import SessionMode

logger = logging.getLogger(__name__)

SPARKS_SESSION_BASE = 50
SPARKS_PER_CORRECT = 5
SPARKS_STREAK_5 = 7
SPARKS_STREAK_10 = 10
SPARKS_PERFECT_SESSION = 100
SPARKS_BOSS_BATTLE_WIN = 150
SPARKS_FLASH_RECORD = 200
SPARKS_DAILY_LOGIN = 20

def calculate_sparks(
    mode: SessionMode,
    correct_count: int,
    total_count: int,
    max_streak: int,
    boss_battle_won: bool = False,
    flash_record: bool = False,
    flash_speed_bonus: int = 0,
) -> int:
    sparks = SPARKS_SESSION_BASE

    for i in range(correct_count):
        if max_streak >= 10:
            sparks += SPARKS_STREAK_10
        elif max_streak >= 5:
            sparks += SPARKS_STREAK_5
        else:
            sparks += SPARKS_PER_CORRECT

    if total_count > 0 and correct_count == total_count:
        sparks += SPARKS_PERFECT_SESSION
        logger.info("Perfect session bonus: +%d", SPARKS_PERFECT_SESSION)

    if boss_battle_won:
        sparks += SPARKS_BOSS_BATTLE_WIN

    if mode == SessionMode.FLASH:

        sparks += max(0, flash_speed_bonus)
        if flash_record:
            sparks += SPARKS_FLASH_RECORD

    return sparks

def calculate_flash_speed_bonus(seconds_remaining: float) -> int:
    bonus = max(0, int(seconds_remaining * 3))
    return bonus

class SparkService:
    async def award_sparks(self, db: AsyncSession, user_id: str, amount: int) -> int:
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError(f"User {user_id} not found")

        user.spark_balance += amount
        await db.flush()
        logger.info("Awarded %d sparks to user %s | new balance: %d", amount, user_id, user.spark_balance)
        return user.spark_balance

    async def deduct_sparks(self, db: AsyncSession, user_id: str, amount: int) -> int:
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError(f"User {user_id} not found")

        if user.spark_balance < amount:
            raise ValueError(f"Insufficient sparks: has {user.spark_balance}, needs {amount}")

        user.spark_balance -= amount
        await db.flush()
        logger.info("Deducted %d sparks from user %s | new balance: %d", amount, user_id, user.spark_balance)
        return user.spark_balance

    async def claim_daily_bonus(self, db: AsyncSession, user_id: str) -> tuple[bool, int]:
        today = date.today()
        result = await db.execute(
            select(DailyBonus).where(
                DailyBonus.user_id == user_id,
                DailyBonus.bonus_date == today,
            )
        )
        existing = result.scalar_one_or_none()

        if existing and existing.claimed:
            return False, 0

        if not existing:
            bonus = DailyBonus(user_id=user_id, bonus_date=today, claimed=True)
            db.add(bonus)
        else:
            existing.claimed = True

        user_result = await db.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if user is not None:
            if user.last_login == today - timedelta(days=1):
                user.streak_days = (user.streak_days or 0) + 1
            elif user.last_login != today:
                user.streak_days = 1
            user.last_login = today

        await self.award_sparks(db, user_id, SPARKS_DAILY_LOGIN)
        await db.flush()
        logger.info(
            "Daily bonus claimed by user %s | +%d sparks | streak_days=%s",
            user_id, SPARKS_DAILY_LOGIN, getattr(user, "streak_days", None),
        )
        return True, SPARKS_DAILY_LOGIN
