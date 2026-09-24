import os
import shutil
import uuid

from fastapi import FastAPI, UploadFile, File, Form, HTTPException

from skills_question.question_generator import generate_questions_from_skills
from skills_question.answer_evaluator import evaluate_answer
from skills_question.voice_handler import transcribe_audio
from skills_question.report_generator import generate_report
from skills_question import session as session_store
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.post("/generate-questions-from-skills")
async def generate_questions_from_user_skills(
    skills: str,
    number: int = 5
):
    questions = generate_questions_from_skills(
        skills,
        number
    )

    clean_questions = []
    flat_questions = []  # flattened, ordered list used for session indexing

    for question in questions:
        clean_questions.append({
            "type": question["type"],
            "questions": question["questions"]
        })
        flat_questions.extend(question["questions"])

    session_id = session_store.create_session(skills, flat_questions)

    return {
        "session_id": session_id,
        "method": "skills",
        "skills": skills,
        "questions": clean_questions
    }

@app.post("/generate-report")
async def generate_final_report(
    session_id: str = Form(...),
    candidate_name: str = Form(None)
):
    session = session_store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found or expired")

    if not session["answers"]:
        raise HTTPException(status_code=400, detail="No answers submitted yet")

    return generate_report(session_id, session, candidate_name)


@app.post("/submit-text-answer")
async def submit_text_answer(
    session_id: str = Form(...),
    question_index: int = Form(...),
    answer: str = Form(...)
):
    """
    Validate a typed answer for question `question_index` of the given
    session. The server looks up the real question text itself, so the
    frontend only needs to send the index + the answer.
    """
    question = session_store.get_question(session_id, question_index)
    if question is None:
        raise HTTPException(status_code=404, detail="Session or question index not found")

    result = evaluate_answer(question, answer)
    session_store.save_answer(session_id, question_index, result)

    result["session_id"] = session_id
    result["question_index"] = question_index
    result["progress"] = session_store.get_progress(session_id)
    return result


@app.post("/submit-voice-answer")
async def submit_voice_answer(
    session_id: str = Form(...),
    question_index: int = Form(...),
    audio: UploadFile = File(...)
):
    """
    Same as /submit-text-answer, but the answer is a voice recording that
    gets transcribed first.
    """
    question = session_store.get_question(session_id, question_index)
    if question is None:
        raise HTTPException(status_code=404, detail="Session or question index not found")

    temp_filename = f"/tmp/{uuid.uuid4()}_{audio.filename}"
    with open(temp_filename, "wb") as buffer:
        shutil.copyfileobj(audio.file, buffer)

    try:
        transcribed_text = transcribe_audio(temp_filename)
    finally:
        if os.path.exists(temp_filename):
            os.remove(temp_filename)

    result = evaluate_answer(question, transcribed_text)
    session_store.save_answer(session_id, question_index, result)

    result["session_id"] = session_id
    result["question_index"] = question_index
    result["transcribed_text"] = transcribed_text
    result["source"] = "voice"
    result["progress"] = session_store.get_progress(session_id)
    return result
