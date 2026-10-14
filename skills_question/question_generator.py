import json
import random
import re
from collections import deque

from llm_provider import get_llm, to_text
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

load_dotenv()


# Moderate temperature: enough variety, but low enough to avoid made-up content.
# Variety comes mostly from the random focus areas and the "do not repeat" list.

ANGLES = [
    "core concepts and definitions",
    "practical day-to-day usage",
    "debugging and troubleshooting",
    "best practices",
    "comparing two related things",
    "real-world scenarios",
    "performance and optimisation",
    "common mistakes and pitfalls",
    "how it works under the hood",
    "small code-reading or output-prediction questions",
]

NOT_SKILLS_MESSAGE = (
    "These do not look like real skills. Enter technical or professional skills "
    "such as Python, SQL, React or Communication."
)

_RECENT = {}
_MAX_RECENT = 40


skill_prompt = ChatPromptTemplate.from_template("""
You are an AI technical interviewer.

STEP 1 - Check the input.
Decide whether the text below is a list of REAL technical or professional skills, tools,
subjects or job roles (for example: Python, SQL, React, Data Structures, Communication).
If it is random letters, gibberish, unrelated everyday words, a sentence, or names you do not
recognise as real skills, return exactly:
{{"valid": false, "questions": []}}
Do not guess and do not invent questions for it.

Skills:
{skills}

STEP 2 - Only if the input is valid, write {number} simple one-line technical interview questions.
Rules:
- Ask only about well-established, widely known concepts that have a clear, correct answer.
- Stay strictly inside the listed skills.
- Do not invent library functions, commands, version numbers, statistics or facts.
- If you are not certain something exists, do not ask about it.
- Every question must be clearly different from the others.
- Focus mainly on: {angles}.

Do NOT repeat or paraphrase any of these earlier questions:
{avoid}

Variation code (ignore, just makes this request unique): {seed}

Return ONLY valid JSON, with no extra text, no explanation, and no markdown code fences:
{{
    "valid": true,
    "questions": [
        "question 1",
        "question 2"
    ]
}}
""")


def _extract_json(raw_text: str) -> dict:
    """Strip markdown code fences (```json ... ```) if present and parse JSON."""
    raw_text = to_text(raw_text)
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.MULTILINE).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Model did not return valid JSON: {e}\nRaw response: {raw_text}"
        ) from e


def _norm(text: str) -> str:
    return re.sub(r"\W+", " ", str(text).lower()).strip()


def generate_questions_from_skills(skills: str, number: int = 5, api_key: str = None):
    """
    Returns a list of question groups, e.g.:
    [
        {"type": "skills", "questions": ["q1", "q2", ...]}
    ]
    Raises ValueError (-> HTTP 422) when the input is not real skills.
    """
    chain = skill_prompt | get_llm(api_key, 0.5)

    key = _norm(skills)
    recent = _RECENT.setdefault(key, deque(maxlen=_MAX_RECENT))
    seen = {_norm(q) for q in recent}
    collected = []

    for _ in range(3):
        need = number - len(collected)
        if need <= 0:
            break

        avoid_list = list(recent)[-20:] + collected
        response = chain.invoke({
            "skills": skills,
            "number": need + 2,
            "angles": ", ".join(random.sample(ANGLES, 3)),
            "avoid": "\n".join(f"- {q}" for q in avoid_list) or "None",
            "seed": random.randint(100000, 999999),
        })

        parsed = _extract_json(response.content)

        if parsed.get("valid") is False:
            raise ValueError(NOT_SKILLS_MESSAGE)

        for q in parsed.get("questions", []):
            q = str(q).strip()
            if q and _norm(q) not in seen:
                seen.add(_norm(q))
                collected.append(q)
                if len(collected) == number:
                    break

    if not collected:
        raise ValueError(NOT_SKILLS_MESSAGE)

    recent.extend(collected)

    return [
        {
            "type": "skills",
            "questions": collected
        }
    ]