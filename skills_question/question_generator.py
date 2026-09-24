
import json
import re

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

load_dotenv()


llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0
)


skill_prompt = ChatPromptTemplate.from_template("""
You are an AI technical interviewer.

Skills:
{skills}

Generate {number} simple one-line technical interview questions.

Return ONLY valid JSON, with no extra text, no explanation, and no markdown code fences:
{{
    "questions": [
        "question 1",
        "question 2",
        "question 3"
    ]
}}
""")


def _extract_json(raw_text: str) -> dict:
    """Strip markdown code fences (```json ... ```) if present and parse JSON."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.MULTILINE).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Model did not return valid JSON: {e}\nRaw response: {raw_text}"
        ) from e


def generate_questions_from_skills(skills: str, number: int = 5):
    """
    Returns a list of question groups, e.g.:
    [
        {"type": "skills", "questions": ["q1", "q2", ...]}
    ]
    This shape matches what main.py expects when building clean_questions.
    """
    chain = skill_prompt | llm

    response = chain.invoke({
        "skills": skills,
        "number": number
    })

    parsed = _extract_json(response.content)
    questions_list = parsed.get("questions", [])

    return [
        {
            "type": "skills",
            "questions": questions_list
        }
    ]
