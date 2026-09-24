# AI Interview Platform — Integrated

This wires your three separate FastAPI services together under **one**
root `main.py`, without changing a single line inside any of your
original files. Each service kept its own `app = FastAPI()` and its
own internal imports (`auth.*`, `skills_question.*`, `upload_question.*`)
exactly as you wrote them — they were just moved into matching
folders (Python packages) so those imports resolve, and the new root
`main.py` mounts all three as sub-applications.

## Folder structure

```
interview_platform/
├── main.py                     # NEW — the single entry point, mounts all 3 services
├── .env                        # NEW — put your API key(s) here
├── requirements.txt            # NEW — combined dependencies for all 3 services
│
├── auth/                       # your auth_main.py, database.py, models.py, schemas.py, security.py
│   ├── __init__.py
│   ├── main.py                 # (was auth_main.py — content unchanged)
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   └── security.py
│
├── skills_question/             # your skills-based interview flow
│   ├── __init__.py
│   ├── main.py
│   ├── question_generator.py
│   ├── answer_evaluator.py
│   ├── report_generator.py
│   ├── session.py
│   └── voice_handler.py
│
└── upload_question/              # your resume-upload / RAG interview flow
    ├── __init__.py
    ├── main.py
    ├── rag.py
    ├── question_generator.py
    ├── report.py
    ├── session_store.py
    └── voice_handling.py
```

## How the integration works

Each original `main.py` already used **package-qualified imports**
(e.g. `from skills_question.question_generator import ...` and
`from upload_question.rag import ...`), which is exactly what let them
drop into `skills_question/` and `upload_question/` folders unmodified.
Same for `auth_main.py`, renamed only to `auth/main.py` (a file rename,
not a content change), since it already imported from `auth.*`.

The two services originally each had their own file literally named
`main.py` and `question_generator.py` — that's fine now, since they
live in separate packages (`skills_question/` vs `upload_question/`).

The new root `main.py` imports each service's `app` object and mounts
it under its own URL prefix using FastAPI's `app.mount(...)`:

| Prefix                 | Service                          | Example endpoints |
|-------------------------|-----------------------------------|--------------------|
| `/auth`                 | `auth/main.py`                    | `POST /auth/register`, `POST /auth/login`, `DELETE /auth/delete-account` |
| `/skills-interview`     | `skills_question/main.py`         | `POST /skills-interview/generate-questions-from-skills`, `POST /skills-interview/submit-text-answer`, `POST /skills-interview/submit-voice-answer`, `POST /skills-interview/generate-report` |
| `/resume-interview`     | `upload_question/main.py`         | `POST /resume-interview/generate-questions`, `POST /resume-interview/submit-answer`, `GET /resume-interview/report/{session_id}` |

Each sub-service also gets its own auto-generated Swagger docs at
`/auth/docs`, `/skills-interview/docs`, `/resume-interview/docs`.

## Setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Add your API key(s)** — open `.env` and fill in:
   ```
   GROQ_API_KEY=your_actual_groq_api_key
   ```
   This one key covers every LLM call (question generation, answer
   evaluation, report generation) and both voice-transcription modules
   in both interview services, since they all call Groq.

3. **PostgreSQL for the auth service** — `auth/database.py` still has
   its original hardcoded connection string
   (`postgresql://postgres:bunny@localhost:5432/auth_interview_app`),
   left untouched per your instructions. Make sure a local Postgres
   instance with that database/user/password exists, or edit that
   line yourself if you want it to read from `.env` instead.

4. **Run everything from one process:**
   ```bash
   uvicorn main:app --reload
   ```
   Visit `http://127.0.0.1:8000/` — it lists all mounted services and
   their docs URLs.

## Notes / things left exactly as you gave them

- No logic, routes, prompts, or variable names were changed in any of
  the 17 uploaded files — only file placement (into packages) and, for
  `auth_main.py`, a rename to `auth/main.py` so the root controller can
  import it as `auth.main`.
- `security.py`'s hardcoded `SECRET_KEY` and `database.py`'s hardcoded
  DB credentials were **not** moved to `.env`, since that would mean
  editing those files' contents — happy to do that as a follow-up if
  you'd like.
