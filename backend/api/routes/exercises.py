import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.dependencies import get_current_user
from core.database import get_db
from core.rate_limit import limiter, GENERATE_RATE_LIMIT
from core.sanitization import is_valid_uuid
from models.exercise import Exercise
from models.session import Session as SessionModel, Difficulty
from models.user import User
from schemas.session import ExerciseGenerateRequest, AnswerRequest
from services.generation_service import GenerationService
from services.session_service import SessionService

router = APIRouter(prefix="/exercises", tags=["exercises"])
generation_service = GenerationService()
session_service = SessionService()
logger = logging.getLogger(__name__)

def _exercise_payload(ex: Exercise) -> dict:
    return {
        "id": ex.id,
        "type": ex.exercise_type,
        "position": ex.position,
        "subtopic": ex.subtopic,
        "context_sentence": ex.context_sentence,
        "question": ex.question,
        "options": ex.options,
        "correct_answer": ex.correct_answer if ex.exercise_type == "flashcard" else None,
    }

@router.post("/generate")
@limiter.limit(GENERATE_RATE_LIMIT)
async def generate_exercises(
    request: Request,
    payload: ExerciseGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not is_valid_uuid(payload.session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    try:
        llm_response = await generation_service.generate_session(
            topic=payload.topic,
            mode=payload.mode,
            difficulty=payload.difficulty,
            exercise_count=payload.exercise_count,
            narrative_theme=payload.narrative_theme,
            narrator_personality=payload.narrator_personality,
            weight_map=payload.weight_map,
        )
    except RuntimeError as e:
        logger.error("Generation failed: %s", str(e))
        raise HTTPException(status_code=503, detail="Не вдалося згенерувати контент. Спробуй ще раз за мить.")

    exercises = await session_service.save_exercises(db, payload.session_id, llm_response)
    await db.commit()
    return {
        "session_id": payload.session_id,
        "intro_narrative": llm_response.intro_narrative,
        "final_scene": llm_response.final_scene,
        "exercises": [_exercise_payload(ex) for ex in exercises],
    }

@router.post("/answer")
async def submit_answer(
    request: AnswerRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Exercise).where(Exercise.id == request.exercise_id))
    exercise = result.scalar_one_or_none()
    if not exercise:
        raise HTTPException(status_code=404, detail=f"Exercise {request.exercise_id} not found")

    is_correct_override = None
    explanation_override = None

    if exercise.exercise_type == "fill_blank":
        is_correct_override, explanation_override = await generation_service.validate_fill_blank(
            question=exercise.question,
            correct_answer=exercise.correct_answer,
            user_answer=request.user_answer,
        )

    try:
        is_correct, exercise, session = await session_service.record_answer(
            db=db,
            session_id=exercise.session_id,
            exercise_id=request.exercise_id,
            user_answer=request.user_answer,
            time_spent_ms=request.time_spent_ms,
            is_correct_override=is_correct_override,
            explanation_override=explanation_override,
        )
    except Exception as e:
        logger.error("record_answer failed: %s", str(e))
        raise HTTPException(status_code=400, detail=str(e))

    await db.commit()
    return {
        "is_correct": is_correct,
        "correct_answer": exercise.correct_answer,
        "explanation": exercise.explanation,
        "current_score": session.score,
    }

@router.post("/boss-battle")
async def generate_boss_battle(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not is_valid_uuid(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    result = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    try:
        boss = await generation_service.generate_boss_battle(
            topic=session.topic,
            weight_map=session.weight_map or {},
            narrative_theme=session.narrative_theme,
            narrator_personality=session.narrator_personality,
        )
    except RuntimeError as e:
        logger.error("Boss Battle generation failed: %s", str(e))
        raise HTTPException(status_code=503, detail="Не вдалося згенерувати Boss Battle. Спробуй ще раз.")
    return boss.model_dump()

class ExercisePackRequest(BaseModel):
    session_id: str
    subtopic: str | None = None
    count: int = 5

@router.post("/pack")
@limiter.limit(GENERATE_RATE_LIMIT)
async def generate_exercise_pack(
    request: Request,
    payload: ExercisePackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not is_valid_uuid(payload.session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    result = await db.execute(select(SessionModel).where(SessionModel.id == payload.session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    weight_map = session.weight_map or {}
    subtopic = payload.subtopic
    if not subtopic:
        weakest = sorted(weight_map.items(), key=lambda x: x[1], reverse=True)
        subtopic = weakest[0][0] if weakest else session.topic

    count = max(1, min(payload.count, 10))
    try:
        pack = await generation_service.generate_exercise_pack(
            topic=session.topic,
            subtopic=subtopic,
            difficulty=Difficulty(session.difficulty),
            count=count,
            narrative_theme=session.narrative_theme,
            narrator_personality=session.narrator_personality,
        )
    except RuntimeError as e:
        logger.error("Exercise pack generation failed: %s", str(e))
        raise HTTPException(status_code=503, detail="Не вдалося згенерувати додаткові вправи. Спробуй ще раз.")

    start = await session_service.next_position(db, payload.session_id)
    exercises = await session_service.save_exercises(
        db, payload.session_id, pack, start_position=start, store_narrative=False
    )
    await db.commit()
    return {
        "session_id": payload.session_id,
        "subtopic": subtopic,
        "exercises": [_exercise_payload(ex) for ex in exercises],
    }
