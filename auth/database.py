import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

# Set DATABASE_URL in .env; the fallback is your original local URL.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:bunny@localhost:5432/auth_interview_app",
)

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
