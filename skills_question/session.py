import time
import uuid
from typing import Optional, List, Dict

# NOTE: this is an in-memory store — fine for local dev / a single process.
# If you deploy with multiple workers (gunicorn -w N) or need sessions to
# survive a restart, swap this dict for Redis or a DB table with the same
# functions below (create_session / get_session / save_answer / ...).

_SESSIONS: Dict[str, dict] = {}
SESSION_TTL_SECONDS = 60 * 60  # sessions expire after 1 hour of inactivity


def create_session(skills: str, questions: List[str]) -> str:
    """
    Starts a new interview session for a given skills string + generated
    questions. Returns the session_id the frontend should use for every
    subsequent call (submit answers, generate report).
    """
    session_id = str(uuid.uuid4())
    _SESSIONS[session_id] = {
        "skills": skills,
        "questions": questions,          # flat ordered list of question strings
        "answers": {},                   # question_index (str) -> evaluation dict
        "created_at": time.time(),
        "updated_at": time.time(),
    }
    return session_id


def get_session(session_id: str) -> Optional[dict]:
    _cleanup_expired()
    return _SESSIONS.get(session_id)


def get_question(session_id: str, question_index: int) -> Optional[str]:
    session = _SESSIONS.get(session_id)
    if session is None:
        return None
    try:
        return session["questions"][question_index]
    except (IndexError, TypeError):
        return None


def save_answer(session_id: str, question_index: int, evaluation: dict) -> bool:
    session = _SESSIONS.get(session_id)
    if session is None:
        return False
    session["answers"][str(question_index)] = evaluation
    session["updated_at"] = time.time()
    return True


def get_all_answers(session_id: str) -> List[dict]:
    """Returns evaluated answers in question order (only the ones answered so far)."""
    session = _SESSIONS.get(session_id)
    if session is None:
        return []
    answers = session["answers"]
    return [answers[k] for k in sorted(answers.keys(), key=int)]


def get_progress(session_id: str) -> Optional[dict]:
    session = _SESSIONS.get(session_id)
    if session is None:
        return None
    return {
        "total_questions": len(session["questions"]),
        "answered": len(session["answers"]),
    }


def delete_session(session_id: str) -> None:
    _SESSIONS.pop(session_id, None)


def _cleanup_expired() -> None:
    now = time.time()
    expired = [
        sid for sid, s in _SESSIONS.items()
        if now - s["updated_at"] > SESSION_TTL_SECONDS
    ]
    for sid in expired:
        _SESSIONS.pop(sid, None)
