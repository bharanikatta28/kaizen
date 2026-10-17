from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from auth.database import engine, Base
from auth import models  # noqa: F401  (registers the User table)
from auth.router import router as auth_router
from skills_question.router import router as skills_router
from upload_question.router import router as resume_router

app = FastAPI(title="AI Interview API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables in PostgreSQL
Base.metadata.create_all(bind=engine)

app.include_router(auth_router)     # /auth/...
app.include_router(skills_router)   # /skills/...
app.include_router(resume_router)   # /resume/...


@app.get("/health")
@app.head("/health")
def health():
    return {"status": "ok"}
