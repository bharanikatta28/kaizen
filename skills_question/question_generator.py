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
TEMPERATURE = 0.5

ANGLES = [
    "concepts", "practical usage", "debugging", "best practices",
    "comparisons", "real-world scenarios", "optimization",
    "common mistakes", "internal working", "code output"
]

NOT_SKILLS_MESSAGE = (
    "Enter valid skills, tools, subjects, or job roles "
    "such as Python, SQL, React, or Communication."
)

_RECENT = {}
_MAX_RECENT = 40

skill_prompt = ChatPromptTemplate.from_template("""
You are an AI interviewer.

Validate the input as real technical/professional skills, tools,
subjects, or job roles. Reject gibberish or unrelated text.

Input: {skills}

If invalid, return:
{{"valid": false, "questions": []}}

If valid:
- Generate {number} unique, simple, one-line interview questions.
- Stay within the given skills and focus on: {angles}.
- Use established facts; avoid invented or uncertain information.
- Do not repeat these questions: {avoid}
- Randomly include a general knowledge question with probability 30%.
- Keep every question clear and distinct.
- Start with easy questions and then move to medium ones, so the user gets comfortable.

Variation: {seed}

Return only valid JSON:
{{
  "valid": true,
  "questions": ["question 1", "question 2"]
}}
""")


def _extract_json(raw_text) -> dict:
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
    # Keyword arguments, so the key can never land in the wrong parameter.
    chain = skill_prompt | get_llm(api_key=api_key, temperature=TEMPERATURE)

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