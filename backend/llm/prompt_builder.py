import json
from pathlib import Path
from models.session import SessionMode, Difficulty

TEMPLATES_DIR = Path(__file__).parent / "templates"

DIFFICULTY_INSTRUCTIONS = {
    Difficulty.BEGINNER: "Use simple vocabulary and straightforward facts. Avoid complex concepts.",
    Difficulty.INTERMEDIATE: "Use moderate complexity. Include some nuance and require understanding, not just recall.",
    Difficulty.ADVANCED: "Use complex, nuanced questions. Require synthesis, analysis, and deep understanding.",
}

NARRATIVE_THEMES = {
    "detective": "a noir detective story set in 1940s",
    "space": "an intergalactic space exploration mission",
    "medieval": "a medieval kingdom with knights and magic",
    "cyberpunk": "a dystopian cyberpunk world in 2087",
    "zombie": "a post-apocalyptic zombie survival scenario",
}

NARRATOR_PERSONALITIES = {
    "sarcastic_scientist": "Write all narrative text in the style of a sarcastic but brilliant scientist who makes dry jokes and uses scientific metaphors.",
    "dramatic_bard": "Write all narrative text in the style of a dramatic medieval bard who speaks in flowery, theatrical language.",
    "pirate_captain": "Write all narrative text in the style of a swashbuckling pirate captain. Use nautical metaphors and occasional 'Arrr!'",
    "noir_detective": "Write all narrative text in the style of a hardboiled noir detective. Short, punchy sentences. Cynical observations.",
}

def build_session_prompt(
    topic: str,
    mode: SessionMode,
    difficulty: Difficulty,
    exercise_count: int,
    narrative_theme: str | None = None,
    narrator_personality: str | None = None,
    weight_map: dict[str, float] | None = None,
) -> tuple[str, str]:

    quiz_template = json.loads((TEMPLATES_DIR / "quiz.json").read_text(encoding="utf-8"))
    fill_template = json.loads((TEMPLATES_DIR / "fill_blank.json").read_text(encoding="utf-8"))
    flash_template = json.loads((TEMPLATES_DIR / "flashcard.json").read_text(encoding="utf-8"))

    difficulty_instruction = DIFFICULTY_INSTRUCTIONS[difficulty]

    weak_subtopics_instruction = ""
    if weight_map:
        sorted_weak = sorted(weight_map.items(), key=lambda x: x[1], reverse=True)[:3]
        if sorted_weak:
            names = ", ".join(f'"{s}"' for s, _ in sorted_weak)
            weak_subtopics_instruction = (
                f"\nIMPORTANT: The user struggled with these subtopics previously: {names}. "
                "Make sure to include exercises covering these subtopics, embedding them naturally in the narrative."
            )

    if mode == SessionMode.STORY and narrative_theme:
        theme_desc = NARRATIVE_THEMES.get(narrative_theme, narrative_theme)
        narrative_instruction = (
            f"You are creating a STORY MODE session set in {theme_desc}. "
            "Each exercise must be embedded in the ongoing narrative. "
            "The intro_narrative sets the scene, each context_sentence advances the story, "
            "and the final_scene concludes the adventure."
        )
    else:
        narrative_instruction = (
            "You are creating a CLASSIC MODE session with no story wrapper. "
            "Set intro_narrative and final_scene to empty strings. "
            "context_sentence should briefly introduce the subtopic."
        )

    narrator_instruction = ""
    if narrator_personality and narrator_personality in NARRATOR_PERSONALITIES:
        narrator_instruction = f"\nNARRATOR STYLE: {NARRATOR_PERSONALITIES[narrator_personality]}"

    system_prompt = f"""You are an expert educational content generator. Your task is to create a learning session about: "{topic}".

{narrative_instruction}{narrator_instruction}

DIFFICULTY: {difficulty_instruction}{weak_subtopics_instruction}

RULES:
- Generate ALL content (questions, options, explanations, narratives) in UKRAINIAN language
- Generate exactly {exercise_count} exercises
- Mix exercise types: approximately 50% quiz, 30% fill_blank, 20% flashcard
- Each exercise must cover a DIFFERENT subtopic of "{topic}"
- Every question must be factually accurate
- Explanations must be educational and concise (1-2 sentences)
- Return ONLY valid JSON matching the schema below - no markdown, no extra text
- CRITICAL: quiz "options" must be PLAIN TEXT ONLY - no letter prefixes, no "A -", no "A.", no "B)", no numbering of any kind. Just the answer text itself. Example of CORRECT options: ["Берлін", "Париж", "Лондон", "Рим"]. Example of WRONG options: ["A - Берлін", "B. Париж"]
- CRITICAL: fill_blank "correct_answer" must be SHORT (1-4 words max) and unambiguous - the user must be able to type it exactly
- CRITICAL: a fill_blank "question" must be a COMPLETE DECLARATIVE STATEMENT with a cloze deletion (заповнення пропуску), NEVER an imperative or a question. Do NOT start it with words like "Назвіть", "Вкажіть", "Перелічіть", "Опишіть", "Поясніть", "Який", "Що", "Хто". The [BLANK] must REPLACE exactly the word/phrase given in "correct_answer".
- CRITICAL: substituting "correct_answer" in place of [BLANK] MUST yield a grammatically correct, natural and factually TRUE Ukrainian sentence. Mentally perform this substitution and verify it reads correctly before emitting the exercise.
- CRITICAL: place [BLANK] where the missing key term naturally belongs (usually NOT at the very beginning); the rest of the sentence must give enough context to determine the single correct answer.
- fill_blank GOOD example: {{"question": "Масове знищення нацистами шести мільйонів євреїв під час Другої світової війни дістало назву [BLANK].", "correct_answer": "Голокост"}} - підстановка дає правильне речення.
- fill_blank BAD example (NEVER do this): {{"question": "Назвіть [BLANK] німецької військової злочини під час Другої світової війни.", "correct_answer": "Голокост"}} - це наказ, а підстановка дає беззмістовне речення.

RESPONSE SCHEMA:
{{
  "intro_narrative": "string (2-3 sentences for story mode, empty string for classic)",
  "exercises": [
    {json.dumps(quiz_template, indent=4)},
    {json.dumps(fill_template, indent=4)},
    {json.dumps(flash_template, indent=4)}
  ],
  "final_scene": "string (2-3 sentences concluding the story, empty string for classic)"
}}"""

    user_prompt = f'Generate a {difficulty.value} level learning session about "{topic}" with {exercise_count} exercises.'

    return system_prompt, user_prompt

def build_boss_battle_prompt(
    topic: str,
    weight_map: dict[str, float],
    narrative_theme: str | None = None,
    narrator_personality: str | None = None,
) -> tuple[str, str]:

    boss_template = json.loads((TEMPLATES_DIR / "boss_battle.json").read_text(encoding="utf-8"))

    weak_subtopics = sorted(weight_map.items(), key=lambda x: x[1], reverse=True)[:5]
    subtopic_list = ", ".join(f'"{s}"' for s, _ in weak_subtopics) if weak_subtopics else "general knowledge"

    theme_desc = ""
    if narrative_theme:
        theme_desc = NARRATIVE_THEMES.get(narrative_theme, narrative_theme)
        theme_desc = f" Set the scenario in {theme_desc}."

    narrator_instruction = ""
    if narrator_personality and narrator_personality in NARRATOR_PERSONALITIES:
        narrator_instruction = f"\nNARRATOR STYLE: {NARRATOR_PERSONALITIES[narrator_personality]}"

    system_prompt = f"""You are creating a BOSS BATTLE challenge - the climactic final question of a learning session about "{topic}".{theme_desc}{narrator_instruction}

The user struggled most with these subtopics: {subtopic_list}

Create a complex scenario-based question that:
1. Tests SYNTHESIS of multiple subtopics, not just recall
2. Requires the user to combine knowledge to make a decision or solve a problem
3. Is significantly harder than regular exercises
4. Includes a dramatic scenario that makes the question feel epic

CRITICAL: Generate ALL content (scenario, question, options, explanation) in UKRAINIAN language.
Options must be PLAIN TEXT ONLY - no letter prefixes like "A -", "B.", "C)". Just the answer text.

Return ONLY valid JSON:
{json.dumps(boss_template, indent=2)}"""

    user_prompt = f'Згенеруй Boss Battle питання українською мовою для теми "{topic}". Слабкі підтеми: {subtopic_list}'

    return system_prompt, user_prompt
