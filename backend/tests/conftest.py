import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from unittest.mock import AsyncMock, MagicMock

import os
os.environ.setdefault("LLM_PROVIDER", "groq")
os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret")

from core.config import get_settings
get_settings.cache_clear()

from core.database import Base
from main import app
from core.database import get_db
from api.dependencies import get_current_user
from models.user import User

@pytest_asyncio.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest_asyncio.fixture
async def _engine():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False})
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()

@pytest_asyncio.fixture
async def db_session(_engine):
    Session = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        yield session

@pytest_asyncio.fixture
async def test_user(db_session):
    import uuid as _uuid
    uid = str(_uuid.uuid4())
    user = User(
        id=uid, email=f"{uid}@example.com", username="tester",
        spark_balance=0, owned_items=[],
    )
    db_session.add(user)
    await db_session.flush()
    return user

@pytest_asyncio.fixture
async def client(db_session, test_user):
    async def override_get_db():
        yield db_session

    async def override_current_user():
        return test_user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

@pytest_asyncio.fixture
async def anon_client(db_session):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

def make_llm_response(content: str):
    choice = MagicMock()
    choice.message.content = content
    response = MagicMock()
    response.choices = [choice]
    response.usage.prompt_tokens = 100
    response.usage.completion_tokens = 500
    return response

VALID_SESSION_JSON = """{
  "intro_narrative": "You are a detective in 1943 Berlin.",
  "exercises": [
    {"type": "quiz", "subtopic": "Operation Barbarossa",
     "context_sentence": "A coded message references the eastern campaign.",
     "question": "In what year did Germany invade the Soviet Union?",
     "options": ["1939", "1941", "1943", "1945"], "correct_answer": "1941",
     "explanation": "Operation Barbarossa began on June 22, 1941."},
    {"type": "fill_blank", "subtopic": "D-Day",
     "context_sentence": "The document mentions a major Allied landing.",
     "question": "The Allied invasion of Normandy took place on [BLANK] June 1944.",
     "correct_answer": "6", "explanation": "D-Day occurred on June 6, 1944."},
    {"type": "flashcard", "subtopic": "Leaders",
     "context_sentence": "You find a portrait on the wall.",
     "front": "Who was the British Prime Minister during most of WW2?",
     "back": "Winston Churchill"}
  ],
  "final_scene": "The code is cracked. The war turns."
}"""

VALID_BOSS_JSON = """{
  "scenario": "You must make a critical strategic decision.",
  "question": "Which operation marked the turning point on the Eastern Front?",
  "options": ["Barbarossa", "Stalingrad", "Overlord", "Market Garden"],
  "correct_answer": "Stalingrad",
  "explanation": "The Battle of Stalingrad (1942-43) was the decisive turning point.",
  "subtopics_tested": ["Eastern Front", "Operation Barbarossa", "D-Day"]
}"""
