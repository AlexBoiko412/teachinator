import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from services.spark_service import (
    calculate_sparks, SparkService,
    SPARKS_SESSION_BASE, SPARKS_PERFECT_SESSION, SPARKS_BOSS_BATTLE_WIN,
)
from models.session import SessionMode
from models.user import User

class TestCalculateSparks:

    def test_base_sparks_plus_correct_answers(self):
        sparks = calculate_sparks(
            mode=SessionMode.CLASSIC, correct_count=5,
            total_count=10, max_streak=0,
        )
        assert sparks == SPARKS_SESSION_BASE + 5 * 5

    def test_perfect_session_bonus(self):
        sparks = calculate_sparks(
            mode=SessionMode.STORY, correct_count=10,
            total_count=10, max_streak=3,
        )
        assert sparks >= SPARKS_SESSION_BASE + SPARKS_PERFECT_SESSION

    def test_boss_battle_win_adds_bonus(self):
        without = calculate_sparks(SessionMode.STORY, 5, 10, 3, boss_battle_won=False)
        with_bb = calculate_sparks(SessionMode.STORY, 5, 10, 3, boss_battle_won=True)
        assert with_bb - without == SPARKS_BOSS_BATTLE_WIN

@pytest.mark.asyncio
async def test_award_sparks_updates_balance(db_session: AsyncSession):
    user = User(spark_balance=100)
    db_session.add(user)
    await db_session.flush()

    svc = SparkService()
    new_balance = await svc.award_sparks(db_session, user.id, 50)
    assert new_balance == 150

@pytest.mark.asyncio
async def test_deduct_sparks_raises_on_insufficient_balance(db_session: AsyncSession):
    user = User(spark_balance=30)
    db_session.add(user)
    await db_session.flush()

    svc = SparkService()
    with pytest.raises(ValueError, match="Insufficient sparks"):
        await svc.deduct_sparks(db_session, user.id, 100)
