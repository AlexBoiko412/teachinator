import asyncio
import json
import logging
import time

from openai import AsyncOpenAI, APIError, APIConnectionError, APITimeoutError, RateLimitError
from pydantic import ValidationError

from core.config import get_settings
from llm.prompt_builder import build_session_prompt, build_boss_battle_prompt
from models.session import SessionMode, Difficulty
from schemas.exercise import SessionResponse, BossBattleResponse

logger = logging.getLogger(__name__)
settings = get_settings()

_RETRYABLE = (
    ValidationError,
    json.JSONDecodeError,
    ValueError,
    APITimeoutError,
    APIConnectionError,
    RateLimitError,
    APIError,
)

def _make_client() -> AsyncOpenAI:
    kwargs: dict = {"api_key": settings.active_api_key}
    if settings.active_base_url:
        kwargs["base_url"] = settings.active_base_url
    client = AsyncOpenAI(**kwargs)
    logger.info("LLM client initialised | provider=%s", settings.llm_provider)
    return client

def retry_on_validation_error(max_attempts: int = 3):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except _RETRYABLE as e:
                    last_error = e
                    if attempt < max_attempts:
                        wait = 2 ** (attempt - 1)
                        logger.warning(
                            "Generation attempt %d/%d failed: %s: %s. Retrying in %ds...",
                            attempt, max_attempts, type(e).__name__, str(e)[:200], wait,
                        )
                        await asyncio.sleep(wait)
                    else:
                        logger.error(
                            "All %d generation attempts failed. Last error: %s: %s",
                            max_attempts, type(last_error).__name__, str(last_error),
                        )
            raise RuntimeError(
                f"Failed after {max_attempts} attempts: {last_error}"
            ) from last_error
        return wrapper
    return decorator

class GenerationService:

    def __init__(self, client: AsyncOpenAI | None = None):
        self._client = client

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = _make_client()
        return self._client

    @client.setter
    def client(self, value: AsyncOpenAI) -> None:
        self._client = value

    @retry_on_validation_error(max_attempts=3)
    async def generate_session(
        self,
        topic: str,
        mode: SessionMode,
        difficulty: Difficulty,
        exercise_count: int,
        narrative_theme: str | None = None,
        narrator_personality: str | None = None,
        weight_map: dict[str, float] | None = None,
    ) -> SessionResponse:
        system_prompt, user_prompt = build_session_prompt(
            topic=topic,
            mode=mode,
            difficulty=difficulty,
            exercise_count=exercise_count,
            narrative_theme=narrative_theme,
            narrator_personality=narrator_personality,
            weight_map=weight_map or {},
        )

        model = settings.active_model if mode == SessionMode.STORY else settings.active_model_fast
        temperature = 0.7 if mode == SessionMode.STORY else 0.5
        start_time = time.monotonic()

        logger.info(
            "Generating session | provider=%s model=%s topic=%r mode=%s difficulty=%s count=%d",
            settings.llm_provider, model, topic, mode, difficulty, exercise_count,
        )

        response = await self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=temperature,
            max_tokens=4096,
            timeout=30,
        )

        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        raw = response.choices[0].message.content
        usage = response.usage

        logger.info(
            "LLM response | elapsed_ms=%d prompt_tokens=%d completion_tokens=%d",
            elapsed_ms,
            usage.prompt_tokens if usage else 0,
            usage.completion_tokens if usage else 0,
        )

        data = json.loads(raw)
        session_response = SessionResponse.model_validate(data)
        logger.info("Session validated | exercises=%d", len(session_response.exercises))
        return session_response

    @retry_on_validation_error(max_attempts=3)
    async def generate_boss_battle(
        self,
        topic: str,
        weight_map: dict[str, float],
        narrative_theme: str | None = None,
        narrator_personality: str | None = None,
    ) -> BossBattleResponse:
        system_prompt, user_prompt = build_boss_battle_prompt(
            topic=topic,
            weight_map=weight_map,
            narrative_theme=narrative_theme,
            narrator_personality=narrator_personality,
        )

        start_time = time.monotonic()
        logger.info(
            "Generating Boss Battle | provider=%s topic=%r",
            settings.llm_provider, topic,
        )

        response = await self.client.chat.completions.create(
            model=settings.active_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.8,
            max_tokens=1024,
            timeout=30,
        )

        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        usage = response.usage
        logger.info(
            "Boss Battle received | elapsed_ms=%d prompt_tokens=%d completion_tokens=%d",
            elapsed_ms,
            usage.prompt_tokens if usage else 0,
            usage.completion_tokens if usage else 0,
        )

        raw = response.choices[0].message.content
        data = json.loads(raw)
        return BossBattleResponse.model_validate(data)

    @retry_on_validation_error(max_attempts=3)
    async def generate_exercise_pack(
        self,
        topic: str,
        subtopic: str,
        difficulty: Difficulty,
        count: int = 5,
        narrative_theme: str | None = None,
        narrator_personality: str | None = None,
    ) -> SessionResponse:
        system_prompt, user_prompt = build_session_prompt(
            topic=f"{topic} — поглиблено по підтемі: {subtopic}",
            mode=SessionMode.CLASSIC,
            difficulty=difficulty,
            exercise_count=count,
            narrative_theme=narrative_theme,
            narrator_personality=narrator_personality,
            weight_map={subtopic: 3.0},
        )
        start_time = time.monotonic()
        logger.info("Generating exercise pack | topic=%r subtopic=%r count=%d", topic, subtopic, count)

        response = await self.client.chat.completions.create(
            model=settings.active_model_fast,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.5,
            max_tokens=2048,
            timeout=30,
        )
        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        logger.info("Exercise pack received | elapsed_ms=%d", elapsed_ms)
        data = json.loads(response.choices[0].message.content)
        return SessionResponse.model_validate(data)

    async def validate_fill_blank(
        self,
        question: str,
        correct_answer: str,
        user_answer: str,
    ) -> tuple[bool, str]:
        system_prompt = (
            "Ти суворий але справедливий освітній оцінювач. "
            "Учень відповів на запитання з пропуском. Визнач чи відповідь правильна.\n\n"
            "Правила:\n"
            "- Приймай синоніми та перефразування що передають той самий зміст\n"
            "- Приймай незначні орфографічні помилки (1-2 символи)\n"
            "- Приймай часткові відповіді ТІЛЬКИ якщо вони повністю охоплюють ключове поняття\n"
            "- Відхиляй відповіді що є надто розмитими або неповними\n"
            "- Увесь фідбек має бути українською мовою\n\n"
            'Повертай ТІЛЬКИ валідний JSON: {"is_correct": true/false, "explanation": "короткий фідбек українською (1 речення)"}'
        )
        user_prompt = (
            f"Question: {question}\n"
            f"Correct answer: {correct_answer}\n"
            f"Student's answer: {user_answer}\n\n"
            "Is the student's answer correct?"
        )

        start_time = time.monotonic()
        try:
            response = await self.client.chat.completions.create(
                model=settings.active_model_fast,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=150,
                timeout=15,
            )
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            raw = response.choices[0].message.content
            data = json.loads(raw)
            is_correct = bool(data.get("is_correct", False))
            explanation = data.get("explanation", "")
            logger.info(
                "AI validation | correct=%s elapsed_ms=%d user=%r expected=%r",
                is_correct, elapsed_ms, user_answer, correct_answer,
            )
            return is_correct, explanation
        except Exception as e:
            logger.warning("AI validation failed, falling back to static: %s", str(e))
            is_correct = user_answer.strip().lower() == correct_answer.strip().lower()
            return is_correct, correct_answer
