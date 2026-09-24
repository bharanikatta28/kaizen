import os
import uuid
import tempfile

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException,
    Query
)
from starlette.concurrency import run_in_threadpool

from upload_question.rag import process_resume

from upload_question.question_generator import (
    generate_questions
)
from upload_question.voice_handling import transcribe_audio
from upload_question.report import evaluate_answer, generate_report

from upload_question.session_store import session_store


from fastapi.middleware.cors import CORSMiddleware
app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


# ---------------------------------------------
# Upload Resume -> Generate Questions
# ---------------------------------------------
@app.get("/report/{session_id}")
async def get_report(session_id: str, candidate_name: str = Query(None)):

    session = session_store.get_session(session_id)

    if session is None:
        raise HTTPException(status_code=404, detail="Unknown session_id")

    if not session["answers"]:
        raise HTTPException(status_code=400, detail="No answers submitted yet for this session")

    try:
        report = await run_in_threadpool(generate_report, session_id, session, candidate_name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    return report


@app.post("/generate-questions")
async def create_questions(
    file: UploadFile = File(...),
    count: int = Query(5, ge=1, le=20)
):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    content = await file.read()

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=400,
            detail="File too large (max 10 MB)"
        )

    resume_id = uuid.uuid4().hex

    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".pdf"
    ) as temp_file:

        temp_file.write(content)

        temp_path = temp_file.name

    try:

        # Blocking work (PDF parse, embeddings, LLM calls) is offloaded
        # to a worker thread so it doesn't block the event loop.
        resume_data = await run_in_threadpool(
            process_resume, temp_path, resume_id
        )

        questions = await run_in_threadpool(
            generate_questions, resume_data, count
        )

        # Register this batch of questions in the session store so
        # answers submitted later can be matched back to them.
        session_id, indexed_questions = session_store.create_session(questions)

        return {
            "session_id": session_id,
            "questions": [
                {
                    "question_id": qid,
                    "question": q["question"],
                    "skill_or_project": q["skill_or_project"]
                }
                for qid, q in indexed_questions.items()
            ]
        }

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    finally:

        if os.path.exists(temp_path):
            os.remove(temp_path)


# ---------------------------------------------
# Transcribe a voice recording only (no evaluation).
# Frontend uses this to show the transcript as an editable caption
# before the user explicitly submits it as their answer.
# ---------------------------------------------

@app.post("/transcribe")
async def transcribe(
    audio: UploadFile = File(...)
):

    audio_bytes = await audio.read()

    if len(audio_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=400,
            detail="Audio file too large (max 10 MB)"
        )

    try:
        text = await run_in_threadpool(
            transcribe_audio,
            audio_bytes,
            audio.filename or "answer.webm"
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    return {"text": text}


# ---------------------------------------------
# Submit an answer (typed or voice) -> validate it
# ---------------------------------------------

@app.post("/submit-answer")
async def submit_answer(
    session_id: str = Form(...),
    question_id: str = Form(...),
    answer_type: str = Form(...),  # "typing" or "voice"
    answer_text: str = Form(None),
    audio: UploadFile = File(None)
):

    if answer_type not in ("typing", "voice"):
        raise HTTPException(
            status_code=400,
            detail="answer_type must be 'typing' or 'voice'"
        )

    question = session_store.get_question(session_id, question_id)

    if question is None:
        raise HTTPException(
            status_code=404,
            detail="Unknown session_id or question_id"
        )

    if answer_type == "typing":

        if not answer_text or not answer_text.strip():
            raise HTTPException(
                status_code=400,
                detail="answer_text is required when answer_type is 'typing'"
            )

        final_answer_text = answer_text

    else:  # voice

        if audio is None:
            raise HTTPException(
                status_code=400,
                detail="audio file is required when answer_type is 'voice'"
            )

        audio_bytes = await audio.read()

        if len(audio_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=400,
                detail="Audio file too large (max 10 MB)"
            )

        try:
            final_answer_text = await run_in_threadpool(
                transcribe_audio,
                audio_bytes,
                audio.filename or "answer.webm"
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc))

    try:
        evaluation = await run_in_threadpool(
            evaluate_answer,
            question["question"],
            question["skill_or_project"],
            final_answer_text
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    session_store.save_answer(session_id, question_id, evaluation)

    return {
        "session_id": session_id,
        "question_id": question_id,
        "answer_type": answer_type,
        "evaluation": evaluation
    }


# ---------------------------------------------
# Final report for a session
# ---------------------------------------------
