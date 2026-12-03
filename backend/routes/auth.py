"""
Authentication routes: register, login, profile, admin user list.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.database.connection import get_db
from backend.database import models
from backend.services.auth_service import (
    hash_password,
    verify_password,
    validate_password,
    create_access_token,
    get_current_user,
    require_role,
)

logger = logging.getLogger("backend.routes.auth")

router = APIRouter()


# --- Pydantic Schemas ---

class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool


# --- Public Endpoints ---

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user. First user auto-promotes to admin."""
    # Validate password strength
    pwd_error = validate_password(payload.password)
    if pwd_error:
        raise HTTPException(status_code=400, detail=pwd_error)

    # Check username uniqueness
    if db.query(models.User).filter(models.User.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Username already taken.")

    # Check email uniqueness
    if db.query(models.User).filter(models.User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email already registered.")

    # First user gets admin role
    user_count = db.query(models.User).count()
    role = "admin" if user_count == 0 else "user"

    user = models.User(
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=role,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    logger.info(f"User registered: {user.username} (role={role})")

    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        is_active=user.is_active
    )


@router.post("/login", response_model=TokenResponse)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """OAuth2-compatible login. Returns JWT access token."""
    user = db.query(models.User).filter(models.User.username == form_data.username).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated."
        )

    token = create_access_token(user.id, user.role)
    logger.info(f"User logged in: {user.username}")

    return TokenResponse(access_token=token)


# --- Authenticated Endpoints ---

@router.get("/me", response_model=UserResponse)
async def get_profile(current_user: models.User = Depends(get_current_user)):
    """Get current authenticated user profile."""
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        role=current_user.role,
        is_active=current_user.is_active
    )


# --- Admin Endpoints ---

@router.get("/admin/users", response_model=list[UserResponse])
async def list_users(
    current_user: models.User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    """List all users. Admin only."""
    users = db.query(models.User).order_by(models.User.created_at.desc()).all()
    return [
        UserResponse(
            id=u.id,
            username=u.username,
            email=u.email,
            role=u.role,
            is_active=u.is_active
        )
        for u in users
    ]
