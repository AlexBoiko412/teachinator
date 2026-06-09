import json
import uuid
import pytest
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from models.user import User
from models.session import Session as SessionModel
from schemas.session import SessionCreate, ExerciseGenerateRequest, AnswerRequest
from schemas.exercise import SessionResponse, BossBattleResponse

from api.routes import users as users_route
from api.routes import sessions as sessions_route
from api.routes import shop as shop_route
from api.routes import exercises as exercises_route
from tests.conftest import VALID_SESSION_JSON, VALID_BOSS_JSON

@pytest.mark.asyncio
async def test_users_routes(db_session, test_user):
    me = await users_route.get_me(test_user)
    assert me.id == test_user.id
    bonus = await users_route.claim_daily_bonus(test_user, db_session)
    assert bonus.claimed is True and bonus.sparks_awarded == 20

@pytest.mark.asyncio
async def test_sessions_routes(db_session, test_user):
    created = await sessions_route.create_session(
        SessionCreate(topic="Ancient Rome", mode="story",
                      difficulty="intermediate", exercise_count=5),
        test_user, db_session)
    sid = created["session_id"]

    resp = SessionResponse.model_validate(json.loads(VALID_SESSION_JSON))
    await exercises_route.session_service.save_exercises(db_session, sid, resp)

    summary = await sessions_route.get_session_summary(sid, test_user, db_session)
    assert summary.total_exercises == 3 and summary.final_scene

    detail = await sessions_route.get_session_detail(sid, test_user, db_session)
    assert detail["session_id"] == sid

    listing = await sessions_route.list_sessions(test_user, db_session)
    assert any(s["session_id"] == sid for s in listing)

    done = await sessions_route.complete_session(sid, max_streak=6, current_user=test_user, db=db_session)
    assert done["sparks_earned"] > 0

    for bad in ("bad", str(uuid.uuid4())):
        with pytest.raises(HTTPException):
            await sessions_route.get_session_summary(bad, test_user, db_session)
    with pytest.raises(HTTPException):
        await sessions_route.get_session_detail("bad", test_user, db_session)
    with pytest.raises(HTTPException):
        await sessions_route.complete_session("bad", current_user=test_user, db=db_session)
    with pytest.raises(HTTPException):
        await sessions_route.complete_session(str(uuid.uuid4()), current_user=test_user, db=db_session)

@pytest.mark.asyncio
async def test_shop_routes(db_session, test_user):
    test_user.spark_balance = 500
    await db_session.flush()
    items = await shop_route.get_shop_items(test_user, db_session)
    assert len(items) >= 12

    Req = shop_route.BuyItemRequest
    bought = await shop_route.buy_item(Req(item_id="theme_space"), test_user, db_session)
    assert bought.new_balance == 300
    with pytest.raises(HTTPException):
        await shop_route.buy_item(Req(item_id="theme_space"), test_user, db_session)
    with pytest.raises(HTTPException):
        await shop_route.buy_item(Req(item_id="nope"), test_user, db_session)

    test_user.spark_balance = 1
    await db_session.flush()
    with pytest.raises(HTTPException):
        await shop_route.buy_item(Req(item_id="theme_cyberpunk"), test_user, db_session)

@pytest.mark.asyncio
async def test_exercises_routes(db_session, test_user):
    created = await sessions_route.create_session(
        SessionCreate(topic="World War II", mode="story", narrative_theme="detective",
                      difficulty="intermediate", exercise_count=5),
        test_user, db_session)
    sid = created["session_id"]

    gen_payload = ExerciseGenerateRequest(
        session_id=sid, topic="World War II", mode="story", narrative_theme="detective",
        difficulty="intermediate", exercise_count=5, weight_map={})
    with patch.object(exercises_route.generation_service, "generate_session",
                      new=AsyncMock(return_value=SessionResponse.model_validate(json.loads(VALID_SESSION_JSON)))):
        gen = await exercises_route.generate_exercises.__wrapped__(None, gen_payload, test_user, db_session)
    assert gen["intro_narrative"]
    quiz = next(e for e in gen["exercises"] if e["type"] == "quiz")

    with pytest.raises(HTTPException):
        await exercises_route.generate_exercises.__wrapped__(
            None, ExerciseGenerateRequest(session_id="bad", topic="WW2", mode="classic",
                                          difficulty="intermediate", exercise_count=5, weight_map={}),
            test_user, db_session)

    with patch.object(exercises_route.generation_service, "generate_session",
                      new=AsyncMock(side_effect=RuntimeError("x"))):
        with pytest.raises(HTTPException):
            await exercises_route.generate_exercises.__wrapped__(None, gen_payload, test_user, db_session)

    ans = await exercises_route.submit_answer(
        AnswerRequest(exercise_id=quiz["id"], user_answer="1941", time_spent_ms=900),
        test_user, db_session)
    assert ans["is_correct"] is True

    with pytest.raises(HTTPException):
        await exercises_route.submit_answer(
            AnswerRequest(exercise_id=str(uuid.uuid4()), user_answer="x"), test_user, db_session)

    fb = next(e for e in gen["exercises"] if e["type"] == "fill_blank")
    with patch.object(exercises_route.generation_service, "validate_fill_blank",
                      new=AsyncMock(return_value=(True, "AI feedback"))):
        ans2 = await exercises_route.submit_answer(
            AnswerRequest(exercise_id=fb["id"], user_answer="6"), test_user, db_session)
    assert ans2["explanation"] == "AI feedback"

    with patch.object(exercises_route.generation_service, "generate_boss_battle",
                      new=AsyncMock(return_value=BossBattleResponse.model_validate(json.loads(VALID_BOSS_JSON)))):
        boss = await exercises_route.generate_boss_battle(sid, test_user, db_session)
    assert boss["correct_answer"] == "Stalingrad"
    with pytest.raises(HTTPException):
        await exercises_route.generate_boss_battle("bad", test_user, db_session)
    with pytest.raises(HTTPException):
        await exercises_route.generate_boss_battle(str(uuid.uuid4()), test_user, db_session)
    with patch.object(exercises_route.generation_service, "generate_boss_battle",
                      new=AsyncMock(side_effect=RuntimeError("x"))):
        with pytest.raises(HTTPException):
            await exercises_route.generate_boss_battle(sid, test_user, db_session)

    pack_req = exercises_route.ExercisePackRequest(session_id=sid, subtopic="D-Day", count=3)
    with patch.object(exercises_route.generation_service, "generate_exercise_pack",
                      new=AsyncMock(return_value=SessionResponse.model_validate(json.loads(VALID_SESSION_JSON)))):
        pack = await exercises_route.generate_exercise_pack.__wrapped__(None, pack_req, test_user, db_session)
    assert pack["subtopic"] == "D-Day" and len(pack["exercises"]) == 3

    with patch.object(exercises_route.generation_service, "generate_exercise_pack",
                      new=AsyncMock(return_value=SessionResponse.model_validate(json.loads(VALID_SESSION_JSON)))):
        pack2 = await exercises_route.generate_exercise_pack.__wrapped__(
            None, exercises_route.ExercisePackRequest(session_id=sid), test_user, db_session)
    assert pack2["subtopic"]
    with patch.object(exercises_route.generation_service, "generate_exercise_pack",
                      new=AsyncMock(side_effect=RuntimeError("x"))):
        with pytest.raises(HTTPException):
            await exercises_route.generate_exercise_pack.__wrapped__(None, pack_req, test_user, db_session)
    with pytest.raises(HTTPException):
        await exercises_route.generate_exercise_pack.__wrapped__(
            None, exercises_route.ExercisePackRequest(session_id="bad"), test_user, db_session)
