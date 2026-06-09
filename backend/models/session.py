import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from core.database import Base
import enum

class SessionMode(str, enum.Enum):
    STORY = "story"
    CLASSIC = "classic"
    FLASH = "flash"
    STREAK = "streak"

class Difficulty(str, enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"

class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(200), nullable=False)
    mode: Mapped[str] = mapped_column(String(20), default=SessionMode.STORY)
    narrative_theme: Mapped[str | None] = mapped_column(String(100), nullable=True)
    narrator_personality: Mapped[str | None] = mapped_column(String(100), nullable=True)
    difficulty: Mapped[str] = mapped_column(String(20), default=Difficulty.INTERMEDIATE)
    exercise_count: Mapped[int] = mapped_column(Integer, default=10)

    intro_narrative: Mapped[str | None] = mapped_column(String(500), nullable=True)
    final_scene: Mapped[str | None] = mapped_column(String(600), nullable=True)

    weight_map: Mapped[dict] = mapped_column(JSON, default=dict)
    score: Mapped[int] = mapped_column(Integer, default=0)
    accuracy: Mapped[float] = mapped_column(Float, default=0.0)
    sparks_earned: Mapped[int] = mapped_column(Integer, default=0)
    is_completed: Mapped[bool] = mapped_column(default=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
