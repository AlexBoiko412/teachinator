import json
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from pydantic import ValidationError

from services.generation_service import GenerationService
from models.session import SessionMode, Difficulty
from tests.conftest import make_llm_response, VALID_SESSION_JSON, VALID_BOSS_JSON

@pytest.fixture
def svc():
    with patch("services.generation_service._make_client"):
        service = GenerationService()
        service.client = MagicMock()
        service.client.chat = MagicMock()
        service.client.chat.completions = MagicMock()
        service.client.chat.completions.create = AsyncMock()
        return service

@pytest.mark.asyncio
async def test_generate_session_success(svc):
    svc.client.chat.completions.create.return_value = make_llm_response(VALID_SESSION_JSON)

    result = await svc.generate_session(
        topic="World War II",
        mode=SessionMode.STORY,
        difficulty=Difficulty.INTERMEDIATE,
        exercise_count=3,
        narrative_theme="detective",
    )

    assert result.intro_narrative != ""
    assert len(result.exercises) == 3
    assert result.final_scene != ""
    svc.client.chat.completions.create.assert_called_once()

@pytest.mark.asyncio
async def test_generate_session_uses_fast_model_for_classic(svc):
    svc.client.chat.completions.create.return_value = make_llm_response(VALID_SESSION_JSON)

    from core.config import get_settings
    settings = get_settings()

    await svc.generate_session(
        topic="Math",
        mode=SessionMode.CLASSIC,
        difficulty=Difficulty.BEGINNER,
        exercise_count=3,
    )

    call_kwargs = svc.client.chat.completions.create.call_args
    assert call_kwargs.kwargs["model"] == settings.active_model_fast

@pytest.mark.asyncio
async def test_generate_session_retries_on_invalid_json(svc):
    svc.client.chat.completions.create.return_value = make_llm_response('{"invalid": true}')

    with pytest.raises(RuntimeError, match="Failed after 3 attempts"):
        await svc.generate_session(
            topic="Chemistry",
            mode=SessionMode.CLASSIC,
            difficulty=Difficulty.BEGINNER,
            exercise_count=3,
        )

    assert svc.client.chat.completions.create.call_count == 3

@pytest.mark.asyncio
async def test_generate_session_succeeds_on_second_attempt(svc):
    bad  = make_llm_response('{"bad": "data"}')
    good = make_llm_response(VALID_SESSION_JSON)
    svc.client.chat.completions.create.side_effect = [bad, good]

    result = await svc.generate_session(
        topic="WW2",
        mode=SessionMode.STORY,
        difficulty=Difficulty.INTERMEDIATE,
        exercise_count=3,
        narrative_theme="detective",
    )

    assert len(result.exercises) == 3
    assert svc.client.chat.completions.create.call_count == 2

@pytest.mark.asyncio
async def test_generate_boss_battle_success(svc):
    svc.client.chat.completions.create.return_value = make_llm_response(VALID_BOSS_JSON)

    result = await svc.generate_boss_battle(
        topic="World War II",
        weight_map={"Eastern Front": 1.2, "D-Day": 0.6},
        narrative_theme="detective",
    )

    assert result.correct_answer == "Stalingrad"
    assert len(result.options) == 4
    assert len(result.subtopics_tested) > 0
