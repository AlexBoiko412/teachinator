import json
import uuid
import pytest
import pytest_asyncio
from datetime import date, timedelta
from unittest.mock import AsyncMock, patch, MagicMock

from httpx import AsyncClient

from core.rate_limit import limiter
from core.sanitization import sanitize_text, is_valid_uuid, MAX_TOPIC_LEN
from models.user import User
from models.session import Session as SessionModel, SessionMode
from schemas.exercise import SessionResponse, BossBattleResponse
from services.spark_service import SparkService, calculate_sparks, calculate_flash_speed_bonus
from services.adaptation_service import AdaptationService
from services.session_service import SessionService
from tests.conftest import make_llm_response, VALID_SESSION_JSON, VALID_BOSS_JSON

@pytest.fixture(autouse=True)
def _reset_limiter():
    limiter.reset()
    yield
    limiter.reset()

class TestSanitization:
    def test_strips_html_tags(self):
        assert sanitize_text("<script>alert(1)</script>Друга світова") == "alert(1)Друга світова"

    def test_strips_encoded_tags(self):
        assert "<b>" not in sanitize_text("&lt;b&gt;bold&lt;/b&gt;")

    def test_collapses_whitespace(self):
        assert sanitize_text("  a\n\t  b  ") == "a b"

    def test_truncates_to_max_len(self):
        assert len(sanitize_text("x" * 1000)) == MAX_TOPIC_LEN

    def test_none_returns_empty(self):
        assert sanitize_text(None) == ""

    def test_valid_uuid(self):
        assert is_valid_uuid(str(uuid.uuid4()))
        assert not is_valid_uuid("not-a-uuid")
        assert not is_valid_uuid("")

class TestAdaptationExtra:
    def test_serialize_deserialize_roundtrip(self):
        wm = {"A": 0.6, "B": 1.2}
        assert AdaptationService.deserialize(AdaptationService.serialize(wm)) == wm

    def test_deserialize_empty(self):
        assert AdaptationService.deserialize(None) == {}
        assert AdaptationService.deserialize("") == {}

    def test_get_adaptive_hint_empty(self):
        assert AdaptationService.get_adaptive_hint({}) == []

    def test_sorted_weak_subtopics(self):
        weak = AdaptationService.get_sorted_weak_subtopics({"A": 0.0, "B": 1.5, "C": 0.3})
        assert weak[0]["subtopic"] == "B"
        assert all(w["weight"] > 0 for w in weak)

class TestSparkExtra:
    def test_streak_multiplier_x2(self):
        assert calculate_sparks(SessionMode.STREAK, 3, 10, 12) == 50 + 3 * 10

    def test_flash_speed_bonus_added(self):
        base = calculate_sparks(SessionMode.FLASH, 5, 10, 0)
        assert calculate_sparks(SessionMode.FLASH, 5, 10, 0, flash_speed_bonus=30) - base == 30

    def test_flash_speed_bonus_calc(self):
        assert calculate_flash_speed_bonus(5) == 15
        assert calculate_flash_speed_bonus(0) == 0

@pytest.mark.asyncio
async def test_daily_bonus_updates_streak(db_session):
    svc = SparkService()
    user = User(spark_balance=0, last_login=date.today() - timedelta(days=1), streak_days=4)
    db_session.add(user)
    await db_session.flush()
    claimed, sparks = await svc.claim_daily_bonus(db_session, user.id)
    assert claimed and sparks == 20
    assert user.streak_days == 5
    assert user.last_login == date.today()

@pytest.mark.asyncio
async def test_deduct_sparks_success(db_session):
    svc = SparkService()
    user = User(spark_balance=100)
    db_session.add(user)
    await db_session.flush()
    assert await svc.deduct_sparks(db_session, user.id, 30) == 70

@pytest.mark.asyncio
async def test_generation_retries_on_api_error():
    from openai import APITimeoutError
    from services.generation_service import GenerationService
    from models.session import Difficulty
    svc = GenerationService(client=MagicMock())
    svc.client.chat = MagicMock()
    svc.client.chat.completions = MagicMock()
    svc.client.chat.completions.create = AsyncMock(
        side_effect=[APITimeoutError(request=MagicMock()), make_llm_response(VALID_SESSION_JSON)]
    )
    result = await svc.generate_session(
        topic="X", mode=SessionMode.CLASSIC, difficulty=Difficulty.BEGINNER, exercise_count=3)
    assert len(result.exercises) == 3
    assert svc.client.chat.completions.create.call_count == 2

@pytest.mark.asyncio
async def test_lazy_client_created_on_access():
    from services.generation_service import GenerationService
    svc = GenerationService()
    with patch("services.generation_service._make_client", return_value="LAZY") as mk:
        assert svc.client == "LAZY"
        mk.assert_called_once()

@pytest.mark.asyncio
async def test_get_detail_hides_unanswered_answers(db_session):
    svc = SessionService()
    sess_id = str(uuid.uuid4())
    sess = SessionModel(id=sess_id, user_id="u", topic="T", mode="classic",
                        difficulty="intermediate", exercise_count=2, weight_map={},
                        intro_narrative="intro", final_scene="end")
    db_session.add(sess)
    await db_session.flush()
    resp = SessionResponse.model_validate(json.loads(VALID_SESSION_JSON))
    await svc.save_exercises(db_session, sess_id, resp, store_narrative=False)
    detail = await svc.get_detail(db_session, sess_id)
    assert detail["intro_narrative"] == "intro"
    quiz = next(e for e in detail["exercises"] if e["type"] == "quiz")
    assert quiz["correct_answer"] is None
    flash = next(e for e in detail["exercises"] if e["type"] == "flashcard")
    assert flash["correct_answer"] is not None
    assert await svc.get_detail(db_session, str(uuid.uuid4())) is None

async def _new_session(client, topic="Rome", mode="classic"):
    return (await client.post("/api/sessions", json={
        "topic": topic, "mode": mode, "difficulty": "intermediate", "exercise_count": 5,
    })).json()["session_id"]

@pytest.mark.asyncio
async def test_rate_limit_returns_429(client: AsyncClient):
    sid = await _new_session(client)
    body = {"session_id": sid, "topic": "Rome", "mode": "classic",
            "difficulty": "intermediate", "exercise_count": 5, "weight_map": {}}
    with patch("services.generation_service.GenerationService.generate_session",
               new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = SessionResponse.model_validate(json.loads(VALID_SESSION_JSON))
        statuses = [(await client.post("/api/exercises/generate", json=body)).status_code
                    for _ in range(11)]
    assert 429 in statuses
    assert statuses.count(200) == 10

@pytest.mark.asyncio
async def test_generate_rejects_malformed_session_id(client: AsyncClient):
    resp = await client.post("/api/exercises/generate", json={
        "session_id": "not-a-uuid", "topic": "Rome", "mode": "classic",
        "difficulty": "intermediate", "exercise_count": 5, "weight_map": {},
    })
    assert resp.status_code == 404

@pytest.mark.asyncio
async def test_topic_sanitized_on_create(client: AsyncClient):
    resp = await client.post("/api/sessions", json={
        "topic": "<b>Друга</b> світова", "mode": "classic",
        "difficulty": "intermediate", "exercise_count": 5,
    })
    assert resp.status_code == 201
    assert "<b>" not in resp.json()["topic"]

@pytest.mark.asyncio
async def test_full_session_flow(client: AsyncClient):
    sid = await _new_session(client, "World War II", "story")
    with patch("services.generation_service.GenerationService.generate_session",
               new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = SessionResponse.model_validate(json.loads(VALID_SESSION_JSON))
        gen = (await client.post("/api/exercises/generate", json={
            "session_id": sid, "topic": "World War II", "mode": "story",
            "narrative_theme": "detective", "difficulty": "intermediate",
            "exercise_count": 5, "weight_map": {},
        })).json()

    quiz = next(e for e in gen["exercises"] if e["type"] == "quiz")
    ans = (await client.post("/api/exercises/answer", json={
        "exercise_id": quiz["id"], "user_answer": "1941", "time_spent_ms": 1000,
    })).json()
    assert ans["is_correct"] is True

    summary = (await client.get(f"/api/sessions/{sid}/summary")).json()
    assert summary["final_scene"]
    assert summary["total_exercises"] == 3

    detail = (await client.get(f"/api/sessions/{sid}")).json()
    assert detail["session_id"] == sid and len(detail["exercises"]) == 3

    listing = (await client.get("/api/sessions")).json()
    assert any(s["session_id"] == sid for s in listing)

    done = (await client.post(f"/api/sessions/{sid}/complete?max_streak=0")).json()
    assert done["sparks_earned"] > 0

@pytest.mark.asyncio
async def test_answer_fill_blank_uses_ai_validation(client: AsyncClient):
    sid = await _new_session(client, "WW2")
    with patch("services.generation_service.GenerationService.generate_session",
               new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = SessionResponse.model_validate(json.loads(VALID_SESSION_JSON))
        gen = (await client.post("/api/exercises/generate", json={
            "session_id": sid, "topic": "WW2", "mode": "classic",
            "difficulty": "intermediate", "exercise_count": 5, "weight_map": {},
        })).json()
    fb = next(e for e in gen["exercises"] if e["type"] == "fill_blank")
    with patch("services.generation_service.GenerationService.validate_fill_blank",
               new_callable=AsyncMock) as mock_v:
        mock_v.return_value = (True, "Молодець!")
        ans = (await client.post("/api/exercises/answer", json={
            "exercise_id": fb["id"], "user_answer": "шостого",
        })).json()
    assert ans["is_correct"] is True
    assert ans["explanation"] == "Молодець!"

@pytest.mark.asyncio
async def test_answer_404_for_missing_exercise(client: AsyncClient):
    resp = await client.post("/api/exercises/answer", json={
        "exercise_id": str(uuid.uuid4()), "user_answer": "x",
    })
    assert resp.status_code == 404

@pytest.mark.asyncio
async def test_boss_battle_endpoint(client: AsyncClient):
    sid = await _new_session(client, "WW2", "story")
    with patch("services.generation_service.GenerationService.generate_boss_battle",
               new_callable=AsyncMock) as mock_boss:
        mock_boss.return_value = BossBattleResponse.model_validate(json.loads(VALID_BOSS_JSON))
        resp = await client.post(f"/api/exercises/boss-battle?session_id={sid}")
    assert resp.status_code == 200
    assert resp.json()["correct_answer"] == "Stalingrad"

@pytest.mark.asyncio
async def test_boss_battle_bad_uuid(client: AsyncClient):
    assert (await client.post("/api/exercises/boss-battle?session_id=bad")).status_code == 404

@pytest.mark.asyncio
async def test_exercise_pack_appends(client: AsyncClient):
    sid = await _new_session(client, "WW2")
    with patch("services.generation_service.GenerationService.generate_exercise_pack",
               new_callable=AsyncMock) as mock_pack:
        mock_pack.return_value = SessionResponse.model_validate(json.loads(VALID_SESSION_JSON))
        resp = await client.post("/api/exercises/pack", json={
            "session_id": sid, "subtopic": "D-Day", "count": 3,
        })
    assert resp.status_code == 200
    assert resp.json()["subtopic"] == "D-Day"
    assert len(resp.json()["exercises"]) == 3

@pytest.mark.asyncio
async def test_shop_buy_flow(client: AsyncClient, test_user, db_session):
    test_user.spark_balance = 500
    await db_session.flush()

    items = (await client.get("/api/shop/items")).json()
    assert len(items) >= 12

    buy = await client.post("/api/shop/buy", json={"item_id": "theme_space"})
    assert buy.status_code == 200
    assert buy.json()["new_balance"] == 300

    again = await client.post("/api/shop/buy", json={"item_id": "theme_space"})
    assert again.status_code == 400

@pytest.mark.asyncio
async def test_shop_buy_insufficient_and_missing(client: AsyncClient, test_user, db_session):
    test_user.spark_balance = 5
    await db_session.flush()
    await client.get("/api/shop/items")
    assert (await client.post("/api/shop/buy", json={"item_id": "theme_cyberpunk"})).status_code == 400
    assert (await client.post("/api/shop/buy", json={"item_id": "nope"})).status_code == 404

@pytest.mark.asyncio
async def test_summary_bad_uuid_404(client: AsyncClient):
    assert (await client.get("/api/sessions/bad-id/summary")).status_code == 404
    assert (await client.get(f"/api/sessions/{uuid.uuid4()}/summary")).status_code == 404

@pytest.mark.asyncio
async def test_root_and_health(client: AsyncClient):
    assert (await client.get("/")).status_code == 200
    assert (await client.get("/health")).json()["status"] == "ok"

@pytest.fixture
def gsvc():
    from services.generation_service import GenerationService
    svc = GenerationService(client=MagicMock())
    svc.client.chat = MagicMock()
    svc.client.chat.completions = MagicMock()
    svc.client.chat.completions.create = AsyncMock()
    return svc

@pytest.mark.asyncio
async def test_generate_exercise_pack(gsvc):
    from models.session import Difficulty
    gsvc.client.chat.completions.create.return_value = make_llm_response(VALID_SESSION_JSON)
    result = await gsvc.generate_exercise_pack(
        topic="WW2", subtopic="D-Day", difficulty=Difficulty.INTERMEDIATE, count=3)
    assert len(result.exercises) == 3

@pytest.mark.asyncio
async def test_validate_fill_blank_correct(gsvc):
    gsvc.client.chat.completions.create.return_value = make_llm_response(
        '{"is_correct": true, "explanation": "Правильно"}')
    ok, fb = await gsvc.validate_fill_blank("Q [BLANK]", "Берлін", "берлін")
    assert ok is True and fb == "Правильно"

@pytest.mark.asyncio
async def test_validate_fill_blank_fallback_on_error(gsvc):
    gsvc.client.chat.completions.create = AsyncMock(side_effect=RuntimeError("boom"))
    ok, _ = await gsvc.validate_fill_blank("Q [BLANK]", "Берлін", "берлін")
    assert ok is True
    ok2, _ = await gsvc.validate_fill_blank("Q [BLANK]", "Берлін", "Париж")
    assert ok2 is False

@pytest.mark.asyncio
async def test_generate_503_on_runtime_error(client: AsyncClient):
    sid = await _new_session(client, "Roma")
    with patch("services.generation_service.GenerationService.generate_session",
               new_callable=AsyncMock, side_effect=RuntimeError("fail")):
        resp = await client.post("/api/exercises/generate", json={
            "session_id": sid, "topic": "Roma", "mode": "classic",
            "difficulty": "intermediate", "exercise_count": 5, "weight_map": {},
        })
    assert resp.status_code == 503

@pytest.mark.asyncio
async def test_boss_battle_503(client: AsyncClient):
    sid = await _new_session(client, "Roma", "story")
    with patch("services.generation_service.GenerationService.generate_boss_battle",
               new_callable=AsyncMock, side_effect=RuntimeError("fail")):
        resp = await client.post(f"/api/exercises/boss-battle?session_id={sid}")
    assert resp.status_code == 503

@pytest.mark.asyncio
async def test_boss_battle_session_not_found(client: AsyncClient):
    assert (await client.post(f"/api/exercises/boss-battle?session_id={uuid.uuid4()}")).status_code == 404

@pytest.mark.asyncio
async def test_exercise_pack_default_subtopic_and_503(client: AsyncClient):
    sid = await _new_session(client, "Roma")
    with patch("services.generation_service.GenerationService.generate_exercise_pack",
               new_callable=AsyncMock) as mp:
        mp.return_value = SessionResponse.model_validate(json.loads(VALID_SESSION_JSON))
        ok = await client.post("/api/exercises/pack", json={"session_id": sid})
    assert ok.status_code == 200
    assert ok.json()["subtopic"] == "Roma"
    with patch("services.generation_service.GenerationService.generate_exercise_pack",
               new_callable=AsyncMock, side_effect=RuntimeError("fail")):
        bad = await client.post("/api/exercises/pack", json={"session_id": sid})
    assert bad.status_code == 503
    assert (await client.post("/api/exercises/pack",
                              json={"session_id": str(uuid.uuid4())})).status_code == 404

@pytest.mark.asyncio
async def test_complete_session_not_found(client: AsyncClient):
    assert (await client.post(f"/api/sessions/{uuid.uuid4()}/complete")).status_code == 404
    assert (await client.post("/api/sessions/bad/complete")).status_code == 404

class TestFillBlankCloze:
    def test_good_cloze_accepted(self):
        from schemas.exercise import FillBlankExercise
        ex = FillBlankExercise(type="fill_blank", subtopic="s", context_sentence="c",
            question="Масове знищення євреїв нацистами називають [BLANK].",
            correct_answer="Голокост", explanation="e")
        assert "[BLANK]" in ex.question

    def test_imperative_rejected(self):
        from schemas.exercise import FillBlankExercise
        with pytest.raises(Exception):
            FillBlankExercise(type="fill_blank", subtopic="s", context_sentence="c",
                question="Назвіть [BLANK] німецької військової злочини.",
                correct_answer="Голокост", explanation="e")

    def test_missing_or_multiple_blank_rejected(self):
        from schemas.exercise import FillBlankExercise
        with pytest.raises(Exception):
            FillBlankExercise(type="fill_blank", subtopic="s", context_sentence="c",
                question="Немає маркера тут зовсім.", correct_answer="x", explanation="e")
        with pytest.raises(Exception):
            FillBlankExercise(type="fill_blank", subtopic="s", context_sentence="c",
                question="Тут [BLANK] і ще [BLANK] маркери.", correct_answer="x", explanation="e")
