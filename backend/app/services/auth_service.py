"""Authentication business logic."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import User
from ..security import create_access_token, hash_password, verify_password


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def register(self, email: str, password: str, full_name: str) -> User:
        normalized = email.lower()
        existing = self.db.scalar(select(User).where(User.email == normalized))
        if existing:
            raise ValueError("Email is already registered")
        user = User(
            email=normalized,
            password_hash=hash_password(password),
            full_name=full_name,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, email: str, password: str) -> str:
        user = self.db.scalar(select(User).where(User.email == email.lower()))
        if user is None or not user.is_active or not verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        return create_access_token(user.email)
