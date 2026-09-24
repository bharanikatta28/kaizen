from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from auth.database import engine, Base, get_db
from auth.models import User

from auth.schemas import UserRegister, UserLogin,UserDelete

from auth.security import (
    hash_password,
    verify_password,
    create_token
)


app = FastAPI()


# Create tables in PostgreSQL
Base.metadata.create_all(bind=engine)


@app.post("/register")
def register(
    user: UserRegister,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        User.username == user.username
    ).first()

    if existing_user:

        raise HTTPException(
            status_code=400,
            detail="Username already exists"
        )


    existing_email = db.query(User).filter(
        User.email == user.email
    ).first()

    if existing_email:

        raise HTTPException(
            status_code=400,
            detail="Email already exists"
        )


    hashed_password = hash_password(
        user.password
    )


    new_user = User(
        username=user.username,
        email=user.email,
        password=hashed_password
    )


    db.add(new_user)

    db.commit()

    db.refresh(new_user)


    return {
        "message": "Registration successful"
    }


@app.post("/login")
def login(
    user: UserLogin,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        User.username == user.username
    ).first()


    if not existing_user:

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )


    password_correct = verify_password(
        user.password,
        existing_user.password
    )


    if not password_correct:

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )


    token = create_token(
        existing_user.username
    )
    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer"
    }

@app.delete("/delete-account")
def delete_account(
    user: UserDelete,
    db: Session = Depends(get_db)
):

    # Find the user
    existing_user = db.query(User).filter(
        User.username == user.username
    ).first()

    # User doesn't exist
    if not existing_user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # Check password
    if not verify_password(
        user.password,
        existing_user.password
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect password"
        )

    # Delete user
    db.delete(existing_user)
    db.commit()

    return {
        "message": "Account deleted successfully"
    }
