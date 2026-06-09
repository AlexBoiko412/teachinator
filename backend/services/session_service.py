import logging
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.session import Session as SessionModel
from models.exercise import Exercise
from schemas.session import SessionCreate, SessionSummaryResponse
from schemas.exercise import SessionResponse, AnyExercise, QuizExercise, FillBlankExercise
from services.adaptation_service import AdaptationService

logger = logging.getLogger(__name__)

class SessionService:
    async def create(self, db: AsyncSession, data: SessionCreate) -> SessionModel:
        session = SessionModel(
            user_id=data.user_id,
            topic=data.topic,
            mode=data.mode,
            narrative_theme=data.narrative_theme,
            narrator_personality=data.narrator_personality,
            difficulty=data.difficulty,
            exercise_count=data.exercise_count,
            weight_map={},
        )
        db.add(session)
        await db.flush()
        logger.info("Session created | id=%s topic=%r mode=%s", session.id, session.topic, session.mode)
        return session

    async def save_exercises(
        self,
        db: AsyncSession,
        session_id: str,
        llm_response: SessionResponse,
        start_position: int = 0,
        store_narrative: bool = True,
    ) -> list[Exercise]:

        if store_narrative:
            result = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
            session = result.scalar_one_or_none()
            if session is not None:
                session.intro_narrative = llm_response.intro_narrative or None
                session.final_scene = llm_response.final_scene or None

        exercises = []
        for idx, ex in enumerate(llm_response.exercises):
            db_ex = self._llm_exercise_to_db(ex, session_id, start_position + idx)
            db.add(db_ex)
            exercises.append(db_ex)
        await db.flush()
        return exercises

    async def next_position(self, db: AsyncSession, session_id: str) -> int:
        result = await db.execute(select(Exercise).where(Exercise.session_id == session_id))
        existing = result.scalars().all()
        return max((e.position for e in existing), default=-1) + 1

    def _llm_exercise_to_db(self, ex: AnyExercise, session_id: str, position: int) -> Exercise:
        if isinstance(ex, QuizExercise):
            return Exercise(
                session_id=session_id,
                exercise_type="quiz",
                position=position,
                subtopic=ex.subtopic,
                context_sentence=ex.context_sentence,
                question=ex.question,
                options=ex.options,
                correct_answer=ex.correct_answer,
                explanation=ex.explanation,
            )
        elif isinstance(ex, FillBlankExercise):
            return Exercise(
                session_id=session_id,
                exercise_type="fill_blank",
                position=position,
                subtopic=ex.subtopic,
                context_sentence=ex.context_sentence,
                question=ex.question,
                options=None,
                correct_answer=ex.correct_answer,
                explanation=ex.explanation,
            )
        else:
            return Exercise(
                session_id=session_id,
                exercise_type="flashcard",
                position=position,
                subtopic=ex.subtopic,
                context_sentence=ex.context_sentence,
                question=ex.front,
                options=None,
                correct_answer=ex.back,
                explanation=ex.back,
            )

    async def record_answer(
        self,
        db: AsyncSession,
        session_id: str,
        exercise_id: str,
        user_answer: str,
        time_spent_ms: int | None,
        is_correct_override: bool | None = None,
        explanation_override: str | None = None,
    ) -> tuple[bool, Exercise, SessionModel]:
        result = await db.execute(select(Exercise).where(Exercise.id == exercise_id))
        exercise = result.scalar_one()

        result2 = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
        session = result2.scalar_one()

        if is_correct_override is not None:
            is_correct = is_correct_override
        elif exercise.exercise_type == "fill_blank":
            is_correct = user_answer.strip().lower() == exercise.correct_answer.strip().lower()
        elif exercise.exercise_type == "flashcard":
            is_correct = user_answer.lower() in ("know", "yes", "1", "true")
        else:
            is_correct = user_answer == exercise.correct_answer

        if explanation_override:
            exercise.explanation = explanation_override

        exercise.user_answer = user_answer
        exercise.is_correct = is_correct
        exercise.time_spent_ms = time_spent_ms
        exercise.answered_at = datetime.utcnow()

        session.weight_map = AdaptationService.update_weights(
            session.weight_map or {}, exercise.subtopic, is_correct
        )

        if is_correct:
            session.score += 10

        await db.flush()
        return is_correct, exercise, session

    async def complete_session(
        self,
        db: AsyncSession,
        session_id: str,
        sparks_earned: int,
    ) -> SessionModel:
        result = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
        session = result.scalar_one()

        result2 = await db.execute(
            select(Exercise).where(Exercise.session_id == session_id, Exercise.is_correct.isnot(None))
        )
        answered = result2.scalars().all()

        correct = sum(1 for e in answered if e.is_correct)
        total = len(answered)
        session.accuracy = round(correct / total, 4) if total > 0 else 0.0
        session.sparks_earned = sparks_earned
        session.is_completed = True
        session.completed_at = datetime.utcnow()

        await db.flush()
        return session

    async def get_summary(self, db: AsyncSession, session_id: str) -> SessionSummaryResponse:
        result = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
        session = result.scalar_one()

        result2 = await db.execute(select(Exercise).where(Exercise.session_id == session_id))
        exercises = result2.scalars().all()

        answered = [e for e in exercises if e.is_correct is not None]
        correct_count = sum(1 for e in answered if e.is_correct)

        weak = AdaptationService.get_sorted_weak_subtopics(session.weight_map or {})

        return SessionSummaryResponse(
            session_id=session_id,
            topic=session.topic,
            mode=session.mode,
            score=session.score,
            accuracy=session.accuracy,
            sparks_earned=session.sparks_earned,
            total_exercises=len(exercises),
            correct_count=correct_count,
            weak_subtopics=weak,
            final_scene=session.final_scene,
        )

    async def get_detail(self, db: AsyncSession, session_id: str) -> dict | None:
        result = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
        session = result.scalar_one_or_none()
        if session is None:
            return None

        result2 = await db.execute(
            select(Exercise).where(Exercise.session_id == session_id).order_by(Exercise.position)
        )
        exercises = result2.scalars().all()

        ex_payload = []
        for e in exercises:
            answered = e.is_correct is not None
            reveal = answered or e.exercise_type == "flashcard"
            ex_payload.append({
                "id": e.id,
                "type": e.exercise_type,
                "position": e.position,
                "subtopic": e.subtopic,
                "context_sentence": e.context_sentence,
                "question": e.question,
                "options": e.options,
                "correct_answer": e.correct_answer if reveal else None,
                "explanation": e.explanation if answered else None,
                "user_answer": e.user_answer,
                "is_correct": e.is_correct,
            })

        return {
            "session_id": session.id,
            "user_id": session.user_id,
            "topic": session.topic,
            "mode": session.mode,
            "narrative_theme": session.narrative_theme,
            "narrator_personality": session.narrator_personality,
            "difficulty": session.difficulty,
            "exercise_count": session.exercise_count,
            "intro_narrative": session.intro_narrative,
            "final_scene": session.final_scene,
            "score": session.score,
            "accuracy": session.accuracy,
            "sparks_earned": session.sparks_earned,
            "is_completed": session.is_completed,
            "weight_map": session.weight_map or {},
            "exercises": ex_payload,
        }

    async def list_sessions(self, db: AsyncSession, user_id: str) -> list[SessionModel]:
        result = await db.execute(
            select(SessionModel)
            .where(SessionModel.user_id == user_id)
            .order_by(SessionModel.created_at.desc())
        )
        return result.scalars().all()
