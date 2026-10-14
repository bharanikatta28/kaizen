
import json
import logging
from collections import OrderedDict
from datetime import datetime

# Reuse the LLM client and JSON helper already defined in answer_evaluator.py
from skills_question.answer_evaluator import _extract_json
from llm_provider import get_llm

logger = logging.getLogger(__name__)

MAX_SCORE = 10
CORRECT_MIN = 7   # score >= 7 -> correct
PARTIAL_MIN = 4   # score 4-6  -> partially correct, below 4 -> incorrect


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def _pct(part, whole) -> int:
    return round(100 * part / whole) if whole else 0


def _rating(score_percent: int) -> str:
    if score_percent >= 85:
        return "Excellent Performance"
    if score_percent >= 70:
        return "Good Performance"
    if score_percent >= 50:
        return "Average Performance"
    return "Needs Improvement"


def _parse_skills(skills: str) -> list:
    return [s.strip() for s in skills.replace("\n", ",").replace(";", ",").split(",") if s.strip()]


def _match_skill(name: str, skills: list) -> str:
    """Map whatever the model returned back to one of the entered skills."""
    for s in skills:
        if s.lower() == str(name).strip().lower():
            return s
    return "General"


def _analyse_with_llm(rows: list, skills: list, api_key: str = None) -> dict:
    """
    One LLM call that (a) tags each question with one of the entered skills
    and (b) writes the qualitative feedback. All numbers are computed in
    Python afterwards, never taken from the model.
    """
    default = {
        "question_skills": [],
        "summary": "",
        "improvement_advice": "",
        "motivational_quote": "Keep practicing, you're on the right track!",
        "strengths": [],
        "areas_to_improve": [],
        "recommended_topics": [],
    }

    prompt = f"""
You are reviewing a technical interview.

Skills tested: {json.dumps(skills)}

Questions and results (JSON):
{json.dumps(rows, indent=2)}

Rules:
- Use ONLY the questions, scores and feedback above. Do not invent anything about the candidate.
- Strengths must come from questions that scored 7 or more.
- Areas to improve must come from questions that scored below 7 or were not answered.
- Recommended topics must be directly related to the skills tested and to the weak questions. Do not add unrelated topics.
- If there is little evidence, write fewer points instead of guessing.

Return ONLY valid JSON, with no extra text and no markdown fences:
{{
  "question_skills": [{{"index": 0, "skill": "<exactly one of the skills tested>"}}],
  "summary": "<2 sentences on what the candidate did well>",
  "improvement_advice": "<1-2 sentences on what to improve>",
  "motivational_quote": "<one short encouraging line>",
  "strengths": ["<up to 4 short points, only if supported by the data>"],
  "areas_to_improve": ["<up to 3 short points, only if supported by the data>"],
  "recommended_topics": ["<up to 4 short topics related to the tested skills>"]
}}
"""

    try:
        data = _extract_json(get_llm(api_key, 0).invoke(prompt).content)
        if not isinstance(data, dict):
            return default
        for key, value in default.items():
            data.setdefault(key, value)
        return data
    except Exception as exc:
        # A failed LLM call must not break the report; numbers still work.
        logger.warning("Report analysis failed: %s", exc)
        return default


# --------------------------------------------------
# MAIN ENTRY POINT
# --------------------------------------------------

def generate_report(session_id: str, session: dict, candidate_name: str = None,
                    interview_type: str = "Technical Interview", api_key: str = None) -> dict:
    """
    session is the dict from session.py:
        {"skills": str, "questions": [str], "answers": {"0": evaluation},
         "created_at": float, ...}
    Questions with no saved answer (or an empty answer) count as unanswered.
    """
    questions = session.get("questions", [])
    answers = session.get("answers", {})
    skills = _parse_skills(session.get("skills", ""))
    total = len(questions)

    if not total:
        raise ValueError("No questions found for this session")

    # ---- per-question rows ----
    rows = []
    for i, question in enumerate(questions):
        ev = answers.get(str(i))
        answered = bool(ev and (ev.get("answer") or "").strip())
        rows.append({
            "index": i,
            "question": question,
            "answered": answered,
            "score": ev.get("score", 0) if answered else None,
            "feedback": ev.get("feedback", "") if answered else "",
        })

    analysis = _analyse_with_llm(rows, skills, api_key)
    skill_of = {
        item.get("index"): _match_skill(item.get("skill", ""), skills)
        for item in analysis["question_skills"] if isinstance(item, dict)
    }

    # ---- aggregate numbers (all computed here) ----
    dist = {"correct": 0, "partially_correct": 0, "incorrect": 0, "unanswered": 0}
    question_scores = []
    by_skill = OrderedDict((s, {"score": 0, "questions": 0}) for s in skills)

    for row in rows:
        i, score = row["index"], row["score"]
        skill = skill_of.get(i, "General")
        bucket = by_skill.setdefault(skill, {"score": 0, "questions": 0})
        bucket["questions"] += 1

        question_scores.append({"question": f"Q{i + 1}", "score": score, "max_score": MAX_SCORE})

        if score is None:
            dist["unanswered"] += 1
            continue

        bucket["score"] += score
        if score >= CORRECT_MIN:
            dist["correct"] += 1
        elif score >= PARTIAL_MIN:
            dist["partially_correct"] += 1
        else:
            dist["incorrect"] += 1

    skill_analysis = [
        {
            "skill": s,
            "percent": _pct(d["score"], d["questions"] * MAX_SCORE),
            "questions": d["questions"],
            "score": d["score"],
            "max_score": d["questions"] * MAX_SCORE,
        }
        for s, d in by_skill.items() if d["questions"] > 0
    ]

    earned = sum(d["score"] for d in by_skill.values())
    overall_pct = _pct(earned, total * MAX_SCORE)  # unanswered counts as 0

    # ---- date, time, duration ----
    created_at = session.get("created_at")
    start = datetime.fromtimestamp(created_at) if created_at else datetime.now()
    duration = round((datetime.now() - start).total_seconds() / 60) if created_at else None

    return {
        "report_title": "AI Interview Report",
        "tagline": "Your performance insights, powered by AI",
        "interview_date": start.strftime("%Y-%m-%d"),
        "interview_time": start.strftime("%H:%M"),
        "candidate_information": {
            "name": candidate_name,
            "skills": skills,
            "interview_type": interview_type,
            "duration_minutes": duration,
            "session_id": session_id,
        },
        "overall_performance": {
            "score_percent": overall_pct,
            "rating": _rating(overall_pct),
            "total_questions": total,
            "answered": total - dist["unanswered"],
            "unanswered": dist["unanswered"],
        },
        "answer_distribution": {
            "total": total,
            **{k: {"count": v, "percent": _pct(v, total)} for k, v in dist.items()},
        },
        "skill_wise_performance": [
            {"skill": s["skill"], "percent": s["percent"]} for s in skill_analysis
        ],
        "question_wise_scores": question_scores,
        "overall_feedback": {
            "summary": analysis["summary"],
            "improvement_advice": analysis["improvement_advice"],
            "motivational_quote": analysis["motivational_quote"],
        },
        "skill_analysis": skill_analysis,
        "strengths": analysis["strengths"],
        "areas_to_improve": analysis["areas_to_improve"],
        "recommended_topics": analysis["recommended_topics"],
        "footer_message": "Keep learning. Every interview makes you stronger!",
    }