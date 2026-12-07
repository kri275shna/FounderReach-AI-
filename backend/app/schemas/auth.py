"""Pydantic schemas for user registration, login, and identity responses."""

import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """Payload for new user registration."""

    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    """Payload for user login."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    """Publicly safe representation of the authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    has_approved_profile: bool = False


class AuthResponse(BaseModel):
    """JWT token and user details returned on login or registration."""

    user: UserPublic
    access_token: str
    token_type: str = "bearer"
