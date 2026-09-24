"""
Top-level entry point for the integrated AI Interview Platform.

This file does NOT change any logic from the three original services.
It simply imports each service's existing `app = FastAPI()` object and
mounts it as a sub-application under its own URL prefix, so all three
run together as one process on one port:

    /auth               -> auth/main.py              (register, login, delete account)
    /skills-interview    -> skills_question/main.py    (skills -> questions -> answers -> report)
    /resume-interview    -> upload_question/main.py    (resume PDF -> RAG -> questions -> answers -> report)

Run it with:
    uvicorn main:app --reload

Interactive docs for each sub-service (FastAPI auto-generates these):
    http://127.0.0.1:8000/auth/docs
    http://127.0.0.1:8000/skills-interview/docs
    http://127.0.0.1:8000/resume-interview/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from auth.main import app as auth_app
from skills_question.main import app as skills_question_app
from upload_question.main import app as upload_question_app

app = FastAPI(title="AI Interview Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount each existing service exactly as-is, under its own prefix.
app.mount("/auth", auth_app)
app.mount("/skills-interview", skills_question_app)
app.mount("/resume-interview", upload_question_app)


@app.get("/")
def root():
    return {
        "service": "AI Interview Platform",
        "mounted_services": {
            "auth": "/auth",
            "skills_question": "/skills-interview",
            "upload_question": "/resume-interview",
        },
        "docs": {
            "auth": "/auth/docs",
            "skills_question": "/skills-interview/docs",
            "upload_question": "/resume-interview/docs",
        },
    }
