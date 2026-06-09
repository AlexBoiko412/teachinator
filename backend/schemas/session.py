from pydantic import BaseModel, Field, field_validator
from typing import Optional
from models.session import SessionMode, Difficulty
from core.sanitization import sanitize_text, MAX_TOPIC_LEN

class SessionCreate(BaseModel):

    user_id: str = ""
    topic: str = Field(min_length=3, max_length=5000)
    mode: SessionMode = SessionMode.STORY
    narrative_theme: Optional[str] = "detective"
    narrator_personality: Optional[str] = None
    difficulty: Difficulty = Difficulty.INTERMEDIATE
    exercise_count: int = Field(default=10, ge=5, le=15)

    @field_validator("topic", mode="before")
    @classmethod
    def _sanitize_topic(cls, v):
        return sanitize_text(v, MAX_TOPIC_LEN)

class ExerciseGenerateRequest(BaseModel):
    session_id: str
    user_id: str = ""
    topic: str = Field(min_length=3, max_length=5000)
    mode: SessionMode = SessionMode.STORY
    narrative_theme: Optional[str] = "detective"
    narrator_personality: Optional[str] = None
    difficulty: Difficulty = Difficulty.INTERMEDIATE
    exercise_count: int = Field(default=10, ge=5, le=15)
    weight_map: dict[str, float] = Field(default_factory=dict)

    @field_validator("topic", mode="before")
    @classmethod
    def _sanitize_topic(cls, v):
        return sanitize_text(v, MAX_TOPIC_LEN)

class AnswerRequest(BaseModel):
    exercise_id: str
    user_answer: str
    time_spent_ms: Optional[int] = None

class SessionSummaryResponse(BaseModel):
    session_id: str
    topic: str
    mode: str
    score: int
    accuracy: float
    sparks_earned: int
    total_exercises: int
    correct_count: int
    weak_subtopics: list[dict]
    final_scene: Optional[str] = None
