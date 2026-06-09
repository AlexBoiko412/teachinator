import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.dependencies import get_current_user
from core.database import get_db
from core.sanitization import is_valid_uuid
from models.exercise import Exercise
from models.session import Session as SessionModel, SessionMode
from models.user import User
from schemas.session import SessionCreate, SessionSummaryResponse
from services.session_service import SessionService
from services.spark_service import SparkService, calculate_sparks

router = APIRouter(prefix="/sessions", tags=["sessions"])
session_service = SessionService()
spark_service = SparkService()
logger = logging.getLogger(__name__)

@router.post("", status_code=201)
async def create_session(
    data: SessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    data.user_id = current_user.id
    session = await session_service.create(db, data)
    await db.commit()
    return {"session_id": session.id, "topic": session.topic, "mode": session.mode}

@router.get("")
async def list_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sessions = await session_service.list_sessions(db, current_user.id)
    return [
        {
            "session_id": s.id,
            "topic": s.topic,
            "mode": s.mode,
            "score": s.score,
            "accuracy": s.accuracy,
            "sparks_earned": s.sparks_earned,
            "is_completed": s.is_completed,
            "created_at": s.created_at.isoformat(),
        }
        for s in sessions
    ]

@router.get("/{session_id}/summary", response_model=SessionSummaryResponse)
async def get_session_summary(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not is_valid_uuid(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    try:
        return await session_service.get_summary(db, session_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Session not found")

@router.get("/{session_id}")
async def get_session_detail(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not is_valid_uuid(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    detail = await session_service.get_detail(db, session_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return detail

@router.post("/{session_id}/complete")
async def complete_session(
    session_id: str,
    max_streak: int = 0,
    boss_battle_won: bool = False,
    flash_record: bool = False,
    flash_speed_bonus: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not is_valid_uuid(session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    result = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    ex_result = await db.execute(
        select(Exercise).where(
            Exercise.session_id == session_id,
            Exercise.is_correct.isnot(None),
        )
    )
    answered = ex_result.scalars().all()
    correct_count = sum(1 for e in answered if e.is_correct)

    sparks = calculate_sparks(
        mode=SessionMode(session.mode),
        correct_count=correct_count,
        total_count=len(answered),
        max_streak=max_streak,
        boss_battle_won=boss_battle_won,
        flash_record=flash_record,
        flash_speed_bonus=flash_speed_bonus,
    )

    updated = await session_service.complete_session(db, session_id, sparks)
    await spark_service.award_sparks(db, session.user_id, sparks)
    await db.commit()

    return {
        "session_id": session_id,
        "score": updated.score,
        "accuracy": updated.accuracy,
        "sparks_earned": sparks,
    }
