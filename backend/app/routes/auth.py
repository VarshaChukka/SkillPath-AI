"""Authentication routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas.auth import AuthResponse, LoginRequest, RegisterRequest
from ..security import create_access_token
from ..services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, db: Session = Depends(get_db)) -> dict:
    try:
        user = AuthService(db).register(request.email, request.password, request.full_name)
    except ValueError as exc:
        raise HTTPException(status_code=409 if "registered" in str(exc) else 422, detail=str(exc))
    return {
        "id": user.id,
        "email": user.email,
        "access_token": create_access_token(user.email),
    }


@router.post("/login", response_model=AuthResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    try:
        token = AuthService(db).login(request.email, request.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    return AuthResponse(access_token=token)
