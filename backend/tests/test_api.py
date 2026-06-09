import json
import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient

from tests.conftest import VALID_SESSION_JSON

@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_get_me(client: AsyncClient, test_user):
    resp = await client.get("/api/users/me")
    assert resp.status_code == 200
    assert resp.json()["id"] == test_user.id

@pytest.mark.asyncio
async def test_create_session(client: AsyncClient):
    resp = await client.post("/api/sessions", json={
        "topic": "Ancient Rome", "mode": "classic",
        "difficulty": "intermediate", "exercise_count": 5,
    })
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert "session_id" in data
    assert data["topic"] == "Ancient Rome"

@pytest.mark.asyncio
async def test_generate_exercises_with_mocked_llm(client: AsyncClient):
    session_id = (await client.post("/api/sessions", json={
        "topic": "World War II", "mode": "story", "narrative_theme": "detective",
        "difficulty": "intermediate", "exercise_count": 5,
    })).json()["session_id"]

    with patch("services.generation_service.GenerationService.generate_session",
               new_callable=AsyncMock) as mock_gen:
        from schemas.exercise import SessionResponse
        mock_gen.return_value = SessionResponse.model_validate(json.loads(VALID_SESSION_JSON))
        resp = await client.post("/api/exercises/generate", json={
            "session_id": session_id, "topic": "World War II", "mode": "story",
            "narrative_theme": "detective", "difficulty": "intermediate",
            "exercise_count": 5, "weight_map": {},
        })

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["session_id"] == session_id
    assert len(data["exercises"]) == 3
    assert data["intro_narrative"] != ""

@pytest.mark.asyncio
async def test_daily_bonus_idempotent(client: AsyncClient):
    resp1 = await client.post("/api/users/me/daily-bonus")
    assert resp1.status_code == 200
    assert resp1.json()["claimed"] is True
    assert resp1.json()["sparks_awarded"] == 20

    resp2 = await client.post("/api/users/me/daily-bonus")
    assert resp2.status_code == 200
    assert resp2.json()["claimed"] is False
    assert resp2.json()["sparks_awarded"] == 0
