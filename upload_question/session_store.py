import threading
import time
import uuid


class SessionStore:
    """
    Minimal in-memory store linking a resume/question session to its
    generated questions and the answers/evaluations collected so far.

    NOTE: this is process-local and non-persistent - fine for a single
    worker / demo setup. Swap for Redis or a DB before running multiple
    workers, behind a load balancer, or across restarts.
    """

    def __init__(self):
        self._sessions = {}
        self._lock = threading.Lock()

    def create_session(self, questions: list):
        """
        questions: list of {"question": str, "skill_or_project": str}
        Returns (session_id, indexed_questions) where indexed_questions
        maps question_id -> {"question": ..., "skill_or_project": ...}
        """
        session_id = uuid.uuid4().hex

        indexed_questions = {}
        for idx, q in enumerate(questions):
            qid = str(idx)
            indexed_questions[qid] = {
                "question": q.get("question", ""),
                "skill_or_project": q.get("skill_or_project", "")
            }

        with self._lock:
            self._sessions[session_id] = {
                "questions": indexed_questions,
                "answers": {},
                "created_at": time.time()
            }

        return session_id, indexed_questions

    def get_question(self, session_id: str, question_id: str):
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            return session["questions"].get(question_id)

    def save_answer(self, session_id: str, question_id: str, evaluation: dict):
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                raise KeyError(f"Unknown session_id: {session_id}")
            session["answers"][question_id] = evaluation

    def get_session(self, session_id: str):
        with self._lock:
            return self._sessions.get(session_id)


# Single process-wide instance, imported by main.py
session_store = SessionStore()
