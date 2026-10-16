import os

from dotenv import load_dotenv
from pwdlib import PasswordHash
from jose import jwt

load_dotenv()

# Password hashing
password_hash = PasswordHash.recommended()


def hash_password(password: str):
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str):
    return password_hash.verify(password, hashed_password)



SECRET_KEY = os.getenv("SECRET_KEY", "my-secret-key")
ALGORITHM = "HS256"


def create_token(username: str):
    data = {"sub": username}
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)
