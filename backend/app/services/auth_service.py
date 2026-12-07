"""Authentication business logic for user registration and login."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserProfile
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserPublic


def _build_user_public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        has_approved_profile=bool(user.profile and user.profile.is_approved),
    )


def register_user(db: Session, payload: RegisterRequest) -> AuthResponse:
    """Register a new user, provision an empty unapproved profile, and issue a JWT."""
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.flush()

    profile = UserProfile(user_id=user.id)
    db.add(profile)
    db.commit()
    db.refresh(user)

    token = create_access_token(str(user.id))
    return AuthResponse(user=_build_user_public(user), access_token=token)


def authenticate_user(db: Session, payload: LoginRequest) -> AuthResponse:
    """Verify credentials and return a JWT access token."""
    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    token = create_access_token(str(user.id))
    return AuthResponse(user=_build_user_public(user), access_token=token)


def get_user_public(user: User) -> UserPublic:
    """Serialize the currently authenticated user."""
    return _build_user_public(user)
