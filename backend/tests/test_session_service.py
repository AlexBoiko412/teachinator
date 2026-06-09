import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from models.session import Session as SessionModel, SessionMode, Difficulty
from models.exercise import Exercise
from schemas.session import SessionCreate
from services.session_service import SessionService

@pytest.mark.asyncio
async def test_create_session_persists_to_db(db_session: AsyncSession):
    svc = SessionService()
    data = SessionCreate(
        user_id="user-test-123",
        topic="French Revolution",
        mode=SessionMode.STORY,
        narrative_theme="detective",
        difficulty=Difficulty.INTERMEDIATE,
        exercise_count=5,
    )
    session = await svc.create(db_session, data)
    await db_session.flush()

    assert session.id is not None
    assert session.topic == "French Revolution"
    assert session.mode == SessionMode.STORY
    assert session.weight_map == {}

@pytest.mark.asyncio
async def test_get_summary_returns_correct_stats(db_session: AsyncSession):
    svc = SessionService()
    sess_id = str(uuid.uuid4())
    sess = SessionModel(
        id=sess_id, user_id="user-abc", topic="Test topic", mode="classic",
        difficulty="intermediate", exercise_count=3,
        weight_map={"Subtopic A": 0.3}, score=20, accuracy=0.667,
        sparks_earned=80, is_completed=True,
    )
    db_session.add(sess)
    await db_session.flush()

    for i, correct in enumerate([True, True, False]):
        ex = Exercise(
            session_id=sess_id, exercise_type="quiz", position=i,
            subtopic=f"Subtopic {chr(65+i)}", context_sentence="Context",
            question=f"Q{i}", correct_answer="A", explanation="Expl",
            options=["A","B","C","D"],
            user_answer="A" if correct else "B", is_correct=correct,
        )
        db_session.add(ex)
    await db_session.flush()

    summary = await svc.get_summary(db_session, sess_id)
    assert summary.total_exercises == 3
    assert summary.correct_count == 2
    assert len(summary.weak_subtopics) >= 1

@pytest.mark.asyncio
async def test_record_answer_correct_updates_score(db_session: AsyncSession):
    svc = SessionService()
    sess_id = str(uuid.uuid4())
    ex_id = str(uuid.uuid4())

    sess = SessionModel(
        id=sess_id, user_id="u1", topic="History", mode="classic",
        difficulty="intermediate", exercise_count=5,
        weight_map={"Battles": 0.6}, score=0,
    )
    ex = Exercise(
        id=ex_id, session_id=sess_id, exercise_type="quiz", position=0,
        subtopic="Battles", context_sentence="Ctx", question="Q?",
        options=["A","B","C","D"], correct_answer="A", explanation="Exp",
    )
    db_session.add(sess)
    db_session.add(ex)
    await db_session.flush()

    is_correct, _, updated_sess = await svc.record_answer(
        db_session, sess_id, ex_id, user_answer="A", time_spent_ms=1200
    )

    assert is_correct is True
    assert updated_sess.score == 10
    assert updated_sess.weight_map["Battles"] < 0.6

@pytest.mark.asyncio
async def test_record_answer_wrong_increases_weight(db_session: AsyncSession):
    svc = SessionService()
    sess_id = str(uuid.uuid4())
    ex_id = str(uuid.uuid4())

    sess = SessionModel(
        id=sess_id, user_id="u2", topic="Science", mode="classic",
        difficulty="beginner", exercise_count=5, weight_map={}, score=0,
    )
    ex = Exercise(
        id=ex_id, session_id=sess_id, exercise_type="quiz", position=0,
        subtopic="Chemistry", context_sentence="Ctx", question="Q?",
        options=["A","B","C","D"], correct_answer="A", explanation="Exp",
    )
    db_session.add(sess)
    db_session.add(ex)
    await db_session.flush()

    is_correct, _, updated_sess = await svc.record_answer(
        db_session, sess_id, ex_id, user_answer="B", time_spent_ms=3000
    )

    assert is_correct is False
    assert updated_sess.score == 0
    assert updated_sess.weight_map.get("Chemistry", 0) > 0
