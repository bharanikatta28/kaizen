import os
import uuid
import tempfile

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query, Header
from starlette.concurrency import run_in_threadpool

from llm_provider import to_http_error
from upload_question.rag import process_resume
from upload_question.question_generator import generate_questions
from upload_question.voice_handling import transcribe_audio
from upload_question.report import evaluate_answer, generate_report
from upload_question.session_store import session_store

router = APIRouter(prefix="/resume", tags=["Resume Interview"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

# The app sends the user's Google API key in the X-Google-Api-Key header.


# ---------------------------------------------
# Upload Resume -> Generate Questions
# ---------------------------------------------
@router.post("/generate-questions")
async def create_questions(
    file: UploadFile = File(...),
    count: int = Query(5, ge=1, le=20),
    x_google_api_key: str = Header(None),
):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    content = await file.read()

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File too large (max 10 MB)")

    resume_id = uuid.uuid4().hex

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
        temp_file.write(content)
        temp_path = temp_file.name

    try:
        resume_data = await run_in_threadpool(
            process_resume, temp_path, resume_id, x_google_api_key
        )
        questions = await run_in_threadpool(
            generate_questions, resume_data, count, x_google_api_key
        )

        session_id, indexed_questions = session_store.create_session(questions)

        return {
            "session_id": session_id,
            "questions": [
                {
                    "question_id": qid,
                    "question": q["question"],
                    "skill_or_project": q["skill_or_project"],
                }
                for qid, q in indexed_questions.items()
            ],
        }

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    except Exception as exc:
        raise to_http_error(exc)

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


# ---------------------------------------------
# Transcribe only (no evaluation) - Groq Whisper, not used by the app any more
# ---------------------------------------------
@router.post("/transcribe")
async def transcribe(audio: UploadFile = File(...)):
    audio_bytes = await audio.read()

    if len(audio_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="Audio file too large (max 10 MB)")

    try:
        text = await run_in_threadpool(
            transcribe_audio, audio_bytes, audio.filename or "answer.webm"
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    return {"text": text}


# ---------------------------------------------
# Submit an answer (typed or voice) -> evaluate
# ---------------------------------------------
@router.post("/submit-answer")
async def submit_answer(
    session_id: str = Form(...),
    question_id: str = Form(...),
    answer_type: str = Form(...),  # "typing" or "voice"
    answer_text: str = Form(None),
    audio: UploadFile = File(None),
    x_google_api_key: str = Header(None),
):
    if answer_type not in ("typing", "voice"):
        raise HTTPException(status_code=400, detail="answer_type must be 'typing' or 'voice'")

    question = session_store.get_question(session_id, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Unknown session_id or question_id")

    if answer_type == "typing":
        if not answer_text or not answer_text.strip():
            raise HTTPException(
                status_code=400,
                detail="answer_text is required when answer_type is 'typing'",
            )
        final_answer_text = answer_text
    else:
        if audio is None:
            raise HTTPException(
                status_code=400,
                detail="audio file is required when answer_type is 'voice'",
            )

        audio_bytes = await audio.read()
        if len(audio_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=400, detail="Audio file too large (max 10 MB)")

        try:
            final_answer_text = await run_in_threadpool(
                transcribe_audio, audio_bytes, audio.filename or "answer.webm"
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc))

    try:
        evaluation = await run_in_threadpool(
            evaluate_answer,
            question["question"],
            question["skill_or_project"],
            final_answer_text,
            x_google_api_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise to_http_error(exc)

    session_store.save_answer(session_id, question_id, evaluation)

    return {
        "session_id": session_id,
        "question_id": question_id,
        "answer_type": answer_type,
        "evaluation": evaluation,
    }


# ---------------------------------------------
# Final report for a session
# ---------------------------------------------
@router.get("/report/{session_id}")
async def get_report(
    session_id: str,
    candidate_name: str = Query(None),
    x_google_api_key: str = Header(None),
):
    session = session_store.get_session(session_id)

    if session is None:
        raise HTTPException(status_code=404, detail="Unknown session_id")

    if not session["answers"]:
        raise HTTPException(status_code=400, detail="No answers submitted yet for this session")

    try:
        return await run_in_threadpool(
            generate_report, session_id, session, candidate_name, api_key=x_google_api_key
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise to_http_error(exc)