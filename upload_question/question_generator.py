
import hashlib
import json
import logging
import random
import re
from collections import deque

from dotenv import load_dotenv
load_dotenv()

from upload_question.rag import get_llm, _parse_llm_json

logger = logging.getLogger(__name__)


ANGLES = [
    "core concepts and definitions",
    "practical usage in the candidate's projects",
    "design decisions and trade-offs",
    "debugging and troubleshooting",
    "best practices",
    "challenges faced and how they were solved",
    "performance and optimisation",
    "common mistakes and pitfalls",
]

_RECENT = {}
_MAX_RECENT = 40


def _norm(text: str) -> str:
    """Normalize questions for duplicate detection."""
    return re.sub(r"\W+", " ", str(text).lower()).strip()


def generate_questions(
    resume_data,
    question_count=5,
    api_key=None
):
    """Generate progressive interview questions from resume data."""

    skills = resume_data.get("skills", [])
    projects = resume_data.get("projects", [])

    if not skills and not projects:
        raise ValueError(
            "No skills or projects were found in this resume. "
            "Upload a resume that lists your skills or projects."
        )

    if question_count < 1:
        raise ValueError("question_count must be at least 1")

    # Create a key for tracking recent questions for this resume.
    key = hashlib.md5(
        json.dumps(
            [skills, projects],
            sort_keys=True,
            default=str
        ).encode()
    ).hexdigest()

    recent = _RECENT.setdefault(
        key, deque(maxlen=_MAX_RECENT)
    )

    seen = {_norm(q) for q in recent}
    collected = []

    # Retry if the model returns too few usable questions.
    for _ in range(3):
        need = question_count - len(collected)

        if need <= 0:
            break

        avoid_list = (
            list(recent)[-20:]
            + [item["question"] for item in collected]
        )

        avoid_text = "\n".join(
            f"- {question}" for question in avoid_list
        ) or "None"

        angles = random.sample(
            ANGLES, min(3, len(ANGLES))
        )

        prompt = f"""
You are an adaptive technical interviewer.

Generate {need + 2} unique, concise, one-line questions.

ORDER:
1. Start with easy, friendly questions to build confidence.
2. Gradually ask medium-level technical questions.
3. Include exactly one general knowledge (GK) question
   at a random position, unrelated to the resume.

RULES:
- Technical questions must use ONLY the listed skills/projects.
- Do not assume unlisted technologies or project details.
- Ask clear questions based on established facts.
- Avoid duplicate or paraphrased earlier questions.
- Focus on: {", ".join(angles)}.
- Keep the questions distinct and concise.
- The GK question must have a clear, factual answer.
- For GK, set skill_or_project to "General Knowledge".
- For technical questions, use an exact skill/project name.

EARLIER QUESTIONS TO AVOID:
{avoid_text}

SKILLS:
{json.dumps(skills, ensure_ascii=False)}

PROJECTS:
{json.dumps(projects, ensure_ascii=False)}

Variation: {random.randint(100000, 999999)}

Return ONLY valid JSON, with no markdown or explanation:
[
    {{
        "question": "Question here",
        "skill_or_project": "Exact skill/project name or General Knowledge"
    }}
]
"""

        try:
            response = get_llm(api_key, 0.5).invoke(prompt)
            items = _parse_llm_json(response.content)

        except Exception:
            logger.exception("Failed to generate interview questions")
            raise

        if not isinstance(items, list):
            raise ValueError(
                "Model did not return a list of questions"
            )

        # Separate GK from technical questions.
        technical_items = []
        gk_items = []

        for item in items:
            if not isinstance(item, dict):
                continue

            question = str(
                item.get("question", "")
            ).strip()

            if not question:
                continue

            category = str(
                item.get("skill_or_project", "")
            ).strip()

            if category.lower() == "general knowledge":
                gk_items.append({
                    "question": question,
                    "skill_or_project": "General Knowledge",
                })
            else:
                technical_items.append({
                    "question": question,
                    "skill_or_project": category or "General",
                })

        # Collect technical questions first.
        for item in technical_items:
            question = item["question"]
            normalized = _norm(question)

            if normalized in seen:
                continue

            seen.add(normalized)
            collected.append(item)

            if len(collected) >= question_count:
                break

        # Add one GK question if there is room.
        if len(collected) < question_count and gk_items:
            available_gk = [
                item for item in gk_items
                if _norm(item["question"]) not in seen
            ]

            if available_gk:
                gk_question = random.choice(available_gk)

                # Insert the GK question at a random position.
                position = random.randrange(len(collected) + 1)
                collected.insert(position, gk_question)
                seen.add(_norm(gk_question["question"]))

        if len(collected) >= question_count:
            collected = collected[:question_count]
            break

    if not collected:
        raise ValueError(
            "Could not generate questions. Please try again."
        )

    # Save generated questions to prevent repetition.
    recent.extend(
        item["question"] for item in collected
    )

    return collected
