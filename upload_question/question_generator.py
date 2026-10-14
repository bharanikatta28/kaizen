import hashlib
import json
import logging
import os
import random
import re
from collections import deque

from dotenv import load_dotenv
load_dotenv()

from upload_question.rag import get_llm, _parse_llm_json

logger = logging.getLogger(__name__)


# Separate client for question writing. Moderate temperature keeps variety
# without making things up (extraction and grading stay at temperature 0).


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
    return re.sub(r"\W+", " ", str(text).lower()).strip()


def generate_questions(
    resume_data,
    question_count=5,
    api_key=None
):

    skills = resume_data.get("skills", [])
    projects = resume_data.get("projects", [])

    if not skills and not projects:
        raise ValueError(
            "No skills or projects were found in this resume. "
            "Upload a resume that lists your skills or projects."
        )

    key = hashlib.md5(
        json.dumps([skills, projects], sort_keys=True, default=str).encode()
    ).hexdigest()
    recent = _RECENT.setdefault(key, deque(maxlen=_MAX_RECENT))
    seen = {_norm(q) for q in recent}
    collected = []

    for _ in range(3):
        need = question_count - len(collected)
        if need <= 0:
            break

        avoid_list = list(recent)[-20:] + [c["question"] for c in collected]
        avoid_text = "\n".join(f"- {q}" for q in avoid_list) or "None"

        prompt = f"""
You are a technical interviewer.

Generate {need + 2} interview questions
based ONLY on the candidate's skills and projects listed below.
Questions should be simple and one line.

Rules:
- Ask only about things that are written below. Do not assume technologies, tools,
  features or details that are not listed.
- Ask about well-established concepts that have a clear, correct answer.
- Do not invent library functions, commands, version numbers, statistics or facts.
- Every question must be clearly different from the others.
- Focus mainly on: {", ".join(random.sample(ANGLES, 3))}.

Do NOT repeat or paraphrase any of these earlier questions:
{avoid_text}

Variation code (ignore, just makes this request unique): {random.randint(100000, 999999)}

Skills:

{json.dumps(skills, indent=2)}

Projects:

{json.dumps(projects, indent=2)}


Return JSON only, no markdown, in this format:

[
    {{
        "question": "Question here",
        "skill_or_project": "Related skill or project (exactly as written above)"
    }}
]
"""

        response = get_llm(api_key, 0.5).invoke(prompt)
        items = _parse_llm_json(response.content)

        if not isinstance(items, list):
            raise ValueError("Model did not return a list of questions")

        for item in items:
            if not isinstance(item, dict):
                continue
            q = str(item.get("question", "")).strip()
            if q and _norm(q) not in seen:
                seen.add(_norm(q))
                collected.append({
                    "question": q,
                    "skill_or_project": item.get("skill_or_project", "") or "General",
                })
                if len(collected) == question_count:
                    break

    if not collected:
        raise ValueError("Could not generate questions, please try again")

    recent.extend(c["question"] for c in collected)

    return collected