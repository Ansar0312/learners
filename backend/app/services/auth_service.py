from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import Conflict, Unauthorized
from app.models import User
from app.schemas.auth import LoginIn, RegisterIn
from app.security import hash_password, verify_password


def _find_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.username) == username.lower()))


def register(db: Session, data: RegisterIn) -> User:
    if _find_by_username(db, data.username):
        raise Conflict("This username is taken.")
    user = User(username=data.username, password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two registrations with the same name at the same moment
        db.rollback()
        raise Conflict("This username is taken.")
    db.refresh(user)
    return user


def authenticate(db: Session, data: LoginIn) -> User:
    user = _find_by_username(db, data.username)
    if user is None or not verify_password(user.password_hash, data.password):
        raise Unauthorized("Wrong username or password.")
    return user
