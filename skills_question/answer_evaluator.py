import json
import re

from llm_provider import get_llm, to_text
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

load_dotenv()




eval_prompt = ChatPromptTemplate.from_template("""
You are an expert technical interviewer evaluating a candidate's answer.

Question:
{question}

Candidate's Answer:
{answer}

Evaluate the answer strictly on technical correctness, completeness, and clarity.
If the answer is empty, vague, off-topic, or wrong, score it low.

Rules:
- Judge ONLY against well-established, widely accepted technical facts. Do not invent facts, APIs, versions or statistics.
- Base your feedback only on what the candidate actually wrote. Do not assume things they did not say.
- If you are not sure what the correct answer is, say so in the feedback, keep the score moderate, and leave the ideal answer empty.

Return ONLY valid JSON, with no extra text, no explanation, and no markdown code fences:
{{
    "score": <integer 0-10>,
    "is_correct": <true or false>,
    "feedback": "<short 1-3 sentence feedback explaining the score>",
    "correct_answer_summary": "<a brief 1-2 sentence ideal answer using only well-established facts, or an empty string if unsure>"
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


def evaluate_answer(question: str, answer: str, api_key: str = None) -> dict:
    """
    Evaluates a single question/answer pair.

    Returns:
        {
            "question": str,
            "answer": str,
            "score": int (0-10),
            "is_correct": bool,
            "feedback": str,
            "correct_answer_summary": str
        }
    """
    if not answer or not answer.strip():
        return {
            "question": question,
            "answer": answer or "",
            "score": 0,
            "is_correct": False,
            "feedback": "No answer was provided.",
            "correct_answer_summary": ""
        }

    chain = eval_prompt | get_llm(api_key, 0)

    response = chain.invoke({
        "question": question,
        "answer": answer
    })

    parsed = _extract_json(response.content)

    return {
        "question": question,
        "answer": answer,
        "score": parsed.get("score", 0),
        "is_correct": parsed.get("is_correct", False),
        "feedback": parsed.get("feedback", ""),
        "correct_answer_summary": parsed.get("correct_answer_summary", "")
    }