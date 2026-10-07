import os
import shutil
import tempfile

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query
from starlette.concurrency import run_in_threadpool

from skills_question.question_generator import generate_questions_from_skills
from skills_question.answer_evaluator import evaluate_answer
from skills_question.voice_handler import transcribe_audio
from skills_question.report_generator import generate_report
from skills_question import session as session_store

router = APIRouter(prefix="/skills", tags=["Skills Interview"])


@router.post("/generate-questions-from-skills")
async def generate_questions_from_user_skills(
    skills: str = Query(...),
    number: int = Query(5, ge=1, le=20),
):
    try:
        questions = await run_in_threadpool(generate_questions_from_skills, skills, number)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    clean_questions = []
    flat_questions = []  # flattened, ordered list used for session indexing

    for question in questions:
        clean_questions.append({
            "type": question["type"],
            "questions": question["questions"],
        })
        flat_questions.extend(question["questions"])

    session_id = session_store.create_session(skills, flat_questions)

    return {
        "session_id": session_id,
        "method": "skills",
        "skills": skills,
        "questions": clean_questions,
    }


@router.post("/generate-report")
async def generate_final_report(
    session_id: str = Form(...),
    candidate_name: str = Form(None),
):
    session = session_store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found or expired")

    if not session["answers"]:
        raise HTTPException(status_code=400, detail="No answers submitted yet")

    try:
        return await run_in_threadpool(generate_report, session_id, session, candidate_name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/submit-text-answer")
async def submit_text_answer(
    session_id: str = Form(...),
    question_index: int = Form(...),
    answer: str = Form(...),
):
    question = session_store.get_question(session_id, question_index)
    if question is None:
        raise HTTPException(status_code=404, detail="Session or question index not found")

    try:
        result = await run_in_threadpool(evaluate_answer, question, answer)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    session_store.save_answer(session_id, question_index, result)

    result["session_id"] = session_id
    result["question_index"] = question_index
    result["progress"] = session_store.get_progress(session_id)
    return result


@router.post("/submit-voice-answer")
async def submit_voice_answer(
    session_id: str = Form(...),
    question_index: int = Form(...),
    audio: UploadFile = File(...),
):
    question = session_store.get_question(session_id, question_index)
    if question is None:
        raise HTTPException(status_code=404, detail="Session or question index not found")

    suffix = os.path.splitext(audio.filename or "")[1] or ".webm"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as buffer:
        shutil.copyfileobj(audio.file, buffer)
        temp_filename = buffer.name

    try:
        transcribed_text = await run_in_threadpool(transcribe_audio, temp_filename)
    finally:
        if os.path.exists(temp_filename):
            os.remove(temp_filename)

    try:
        result = await run_in_threadpool(evaluate_answer, question, transcribed_text)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    session_store.save_answer(session_id, question_index, result)

    result["session_id"] = session_id
    result["question_index"] = question_index
    result["transcribed_text"] = transcribed_text
    result["source"] = "voice"
    result["progress"] = session_store.get_progress(session_id)
    return result
