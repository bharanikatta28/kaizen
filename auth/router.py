from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth.database import get_db
from auth.models import User
from auth.schemas import UserRegister, UserLogin, UserDelete
from auth.security import hash_password, verify_password, create_token

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register")
def register(user: UserRegister, db: Session = Depends(get_db)):

    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")

    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email already exists")

    new_user = User(
        username=user.username,
        email=user.email,
        password=hash_password(user.password),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "Registration successful"}


@router.post("/login")
def login(user: UserLogin, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(User.username == user.username).first()

    if not existing_user or not verify_password(user.password, existing_user.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = create_token(existing_user.username)

    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer",
    }


@router.delete("/delete-account")
def delete_account(user: UserDelete, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(User.username == user.username).first()

    if not existing_user:
        raise HTTPException(status_code=404, detail="User not found")

    if not verify_password(user.password, existing_user.password):
        raise HTTPException(status_code=401, detail="Incorrect password")

    db.delete(existing_user)
    db.commit()

    return {"message": "Account deleted successfully"}
