"""Authentication schemas."""

from pydantic import BaseModel, EmailStr
from typing import Optional


class LoginRequest(BaseModel):
    """Login request schema."""

    username: str
    password: str


class RegisterRequest(BaseModel):
    """Registration request schema."""

    username: str
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Token response schema."""

    access_token: str
    token_type: str = "bearer"
    expires_in: Optional[int] = None
