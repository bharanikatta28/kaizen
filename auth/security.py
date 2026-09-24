from pwdlib import PasswordHash
from jose import jwt


# Password hashing
password_hash = PasswordHash.recommended()


def hash_password(password: str):
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str):
    return password_hash.verify(password, hashed_password)


# JWT
SECRET_KEY = "my-secret-key"
ALGORITHM = "HS256"


def create_token(username: str):
    data = {
        "sub": username
    }

    token = jwt.encode(
        data,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token
