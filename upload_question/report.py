import json
import logging
from collections import OrderedDict
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()

# Reuse the same cached LLM client and JSON-parsing helpers as the rest
# of the pipeline instead of building a second, drifting copy.
from upload_question.rag import get_llm, _parse_llm_json

logger = logging.getLogger(__name__)

VALID_VERDICTS = {"correct", "partially_correct", "incorrect"}
MAX_SCORE = 10


# --------------------------------------------------
# 1. GRADE A SINGLE ANSWER  (unchanged)
# --------------------------------------------------

def evaluate_answer(question: str, skill_or_project: str, answer_text: str, api_key: str = None) -> dict:
    """
    Grade one candidate answer against its question.

    Returns a dict shaped like:
    {
        "answer": "<the candidate's answer>",
        "score": 0-10,
        "verdict": "correct" | "partially_correct" | "incorrect",
        "feedback": "<short constructive feedback>"
    }
    """

    if not answer_text or not answer_text.strip():
        raise ValueError("answer_text is empty")

    prompt = f"""
You are a strict but fair technical interviewer grading one answer.

Question (related to "{skill_or_project}"):
{question}

Candidate's answer:
{answer_text}

Rules:
- Judge ONLY against well-established, widely accepted technical facts. Do not invent facts, APIs, versions or statistics.
- Base your feedback only on what the candidate actually wrote. Do not assume things they did not say.
- If you are not sure what the correct answer is, say so in the feedback, keep the score moderate, and do not claim a specific correct answer.

Grade the answer. Return JSON only, no markdown, in exactly this shape:
{{
  "answer": "<the candidate's answer, verbatim>",
  "score": <integer 0-10>,
  "verdict": "<one of: correct, partially_correct, incorrect>",
  "feedback": "<1-3 sentences of specific, constructive feedback>"
}}
"""

    response = get_llm(api_key).invoke(prompt)
    evaluation = _parse_llm_json(response.content)

    if not isinstance(evaluation, dict):
        raise ValueError("Model did not return a JSON object for the evaluation")

    evaluation.setdefault("answer", answer_text)

    try:
        score = int(evaluation.get("score", 0))
    except (TypeError, ValueError):
        score = 0
    evaluation["score"] = max(0, min(MAX_SCORE, score))

    verdict = str(evaluation.get("verdict", "")).strip().lower()
    if verdict not in VALID_VERDICTS:
        if evaluation["score"] >= 8:
            verdict = "correct"
        elif evaluation["score"] >= 4:
            verdict = "partially_correct"
        else:
            verdict = "incorrect"
    evaluation["verdict"] = verdict

    evaluation.setdefault("feedback", "")

    return evaluation


# --------------------------------------------------
# 2. HELPERS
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


def _sorted_question_ids(questions: dict) -> list:
    return sorted(questions.keys(), key=lambda k: int(k) if str(k).isdigit() else k)


def _generate_qualitative_feedback(rows: list, api_key: str = None) -> dict:
    """
    One LLM call for the written parts of the report. Numbers are never
    taken from the model - they are all computed in Python.
    """
    default = {
        "summary": "",
        "improvement_advice": "",
        "motivational_quote": "Keep practicing, you're on the right track!",
        "strengths": [],
        "areas_to_improve": [],
        "recommended_topics": [],
    }

    prompt = f"""
You are summarizing a candidate's technical interview.

Per-question results (JSON):
{json.dumps(rows, indent=2)}

Rules:
- Use ONLY the questions, scores and feedback above. Do not invent anything about the candidate.
- Strengths must come from questions that scored 7 or more.
- Areas to improve must come from questions that scored below 7 or were not answered.
- Recommended topics must be directly related to the skills or projects asked about. Do not add unrelated topics.
- If there is little evidence, write fewer points instead of guessing.

Return JSON only, no markdown, in exactly this shape:
{{
  "summary": "<2 sentences on what the candidate did well>",
  "improvement_advice": "<1-2 sentences on what to improve>",
  "motivational_quote": "<one short encouraging line>",
  "strengths": ["<up to 4 short points, only if supported by the data>"],
  "areas_to_improve": ["<up to 3 short points, only if supported by the data>"],
  "recommended_topics": ["<up to 4 short topics related to the questions asked>"]
}}
"""

    try:
        data = _parse_llm_json(get_llm(api_key).invoke(prompt).content)
        if not isinstance(data, dict):
            return default
        for key in default:
            data.setdefault(key, default[key])
        return data
    except Exception as exc:
        # A failed summary shouldn't take down the whole report.
        logger.warning("Could not generate report feedback: %s", exc)
        return default


# --------------------------------------------------
# 3. BUILD THE FINAL SESSION REPORT
# --------------------------------------------------

def generate_report(
    session_id: str,
    session: dict,
    candidate_name: str = None,
    interview_type: str = "Technical Interview",
    api_key: str = None,
) -> dict:
    """
    session is the dict from session_store:
        {"questions": {qid: {"question", "skill_or_project"}},
         "answers":   {qid: evaluation},
         "created_at": <unix seconds, optional>}
    Questions with no saved answer are reported as unanswered.
    """

    questions = session.get("questions", {})
    answers = session.get("answers", {})

    if not questions:
        raise ValueError("No questions found for this session")
    if not answers:
        raise ValueError("No evaluations to build a report from")

    total = len(questions)
    dist = {"correct": 0, "partially_correct": 0, "incorrect": 0, "unanswered": 0}
    question_scores = []
    by_skill = OrderedDict()
    llm_rows = []

    for idx, qid in enumerate(_sorted_question_ids(questions), start=1):
        q = questions[qid]
        skill = q.get("skill_or_project") or "General"
        ev = answers.get(qid)

        bucket = by_skill.setdefault(skill, {"score": 0, "questions": 0})
        bucket["questions"] += 1

        if ev is None:
            dist["unanswered"] += 1
            question_scores.append({"question": f"Q{idx}", "score": None, "max_score": MAX_SCORE})
            llm_rows.append({"skill": skill, "question": q.get("question"), "answered": False})
            continue

        score = ev.get("score", 0)
        verdict = ev.get("verdict", "incorrect")
        dist[verdict if verdict in VALID_VERDICTS else "incorrect"] += 1
        bucket["score"] += score
        question_scores.append({"question": f"Q{idx}", "score": score, "max_score": MAX_SCORE})
        llm_rows.append({
            "skill": skill,
            "question": q.get("question"),
            "answer": ev.get("answer"),
            "score": score,
            "verdict": verdict,
            "feedback": ev.get("feedback", ""),
        })

    # Skill-wise numbers (unanswered questions count as 0)
    skill_analysis = []
    for skill, d in by_skill.items():
        max_s = d["questions"] * MAX_SCORE
        skill_analysis.append({
            "skill": skill,
            "percent": _pct(d["score"], max_s),
            "questions": d["questions"],
            "score": d["score"],
            "max_score": max_s,
        })

    earned = sum(d["score"] for d in by_skill.values())
    overall_pct = _pct(earned, total * MAX_SCORE)

    # Date, time and duration
    created_at = session.get("created_at")
    start = datetime.fromtimestamp(created_at) if created_at else datetime.now()
    duration = round((datetime.now() - start).total_seconds() / 60) if created_at else None

    feedback = _generate_qualitative_feedback(llm_rows, api_key)

    return {
        "report_title": "AI Interview Report",
        "tagline": "Your performance insights, powered by AI",
        "interview_date": start.strftime("%Y-%m-%d"),
        "interview_time": start.strftime("%H:%M"),
        "candidate_information": {
            "name": candidate_name,
            "skills": list(by_skill.keys()),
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
            "summary": feedback["summary"],
            "improvement_advice": feedback["improvement_advice"],
            "motivational_quote": feedback["motivational_quote"],
        },
        "skill_analysis": skill_analysis,
        "strengths": feedback["strengths"],
        "areas_to_improve": feedback["areas_to_improve"],
        "recommended_topics": feedback["recommended_topics"],
        "footer_message": "Keep learning. Every interview makes you stronger!",
    }