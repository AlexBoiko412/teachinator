import re
from pydantic import BaseModel, field_validator
from typing import Literal

_OPTION_PREFIX = re.compile(r'^[A-Da-d]\s*[—\-–\.:\)]\s*')

def _strip_option_prefix(text: str) -> str:
    return _OPTION_PREFIX.sub('', text).strip()

_FB_BAD_LEAD = (
    "назвіть", "назви", "вкажіть", "вкажи", "перелічіть", "перерахуйте",
    "опишіть", "поясніть", "наведіть", "оберіть", "виберіть", "визначте",
)

class QuizExercise(BaseModel):
    type: Literal["quiz"]
    subtopic: str
    context_sentence: str
    question: str
    options: list[str]
    correct_answer: str
    explanation: str

    @field_validator("options")
    @classmethod
    def clean_and_validate_options(cls, v: list[str]) -> list[str]:
        cleaned = [_strip_option_prefix(o) for o in v]
        if len(cleaned) != 4:
            raise ValueError("quiz must have exactly 4 options")
        return cleaned

    @field_validator("correct_answer")
    @classmethod
    def clean_and_validate_answer(cls, v: str, info) -> str:
        cleaned = _strip_option_prefix(v)
        options = info.data.get("options", [])

        if options and cleaned not in options:
            raise ValueError(
                f"correct_answer '{cleaned}' must be one of the options: {options}"
            )
        return cleaned

class FillBlankExercise(BaseModel):
    type: Literal["fill_blank"]
    subtopic: str
    context_sentence: str
    question: str
    correct_answer: str
    explanation: str

    @field_validator("question")
    @classmethod
    def must_contain_blank(cls, v: str) -> str:
        if v.count("[BLANK]") != 1:
            raise ValueError("fill_blank question must contain exactly one [BLANK] marker")
        first = v.strip().lower().split()[0].strip(",.:;!?–—-") if v.strip() else ""
        if first in _FB_BAD_LEAD:
            raise ValueError(
                "fill_blank question must be a declarative cloze sentence, "
                f"not an imperative starting with '{first}'"
            )
        return v

class FlashcardExercise(BaseModel):
    type: Literal["flashcard"]
    subtopic: str
    context_sentence: str
    front: str
    back: str

    @field_validator("front", "back")
    @classmethod
    def clamp_sides(cls, v: str) -> str:

        return v.strip()[:200]

AnyExercise = QuizExercise | FillBlankExercise | FlashcardExercise

class SessionResponse(BaseModel):
    intro_narrative: str
    exercises: list[AnyExercise]
    final_scene: str

    @field_validator("intro_narrative")
    @classmethod
    def clamp_intro(cls, v: str) -> str:
        return v.strip()[:300]

    @field_validator("final_scene")
    @classmethod
    def clamp_final(cls, v: str) -> str:
        return v.strip()[:400]

class BossBattleResponse(BaseModel):
    scenario: str
    question: str
    options: list[str]
    correct_answer: str
    explanation: str
    subtopics_tested: list[str]

    @field_validator("options")
    @classmethod
    def clean_and_validate_options(cls, v: list[str]) -> list[str]:
        cleaned = [_strip_option_prefix(o) for o in v]
        if len(cleaned) != 4:
            raise ValueError("boss battle must have exactly 4 options")
        return cleaned

    @field_validator("correct_answer")
    @classmethod
    def clean_correct_answer(cls, v: str) -> str:
        return _strip_option_prefix(v)
