"""Authentication endpoints."""

import logging
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel

from config.settings import settings
from services.cache_service import get_cache_service
from utils.security import create_access_token, verify_password, hash_password

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    """Login request model."""

    username: str
    password: str


class TokenResponse(BaseModel):
    """Token response model."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest) -> TokenResponse:
    """Login endpoint.

    Args:
        request: Login request with username and password

    Returns:
        Token response with JWT access token

    Raises:
        HTTPException: If authentication fails
    """
    try:
        # TODO: In production, validate against database
        # For now, this is a placeholder implementation
        # You should query the database to get user and verify password
        
        if not request.username or not request.password:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        # Create token data
        token_data = {
            "sub": request.username,  # Subject (user identifier)
            "username": request.username,
            "type": "access"
        }
        
        # Create access token
        access_token = create_access_token(
            data=token_data,
            expires_delta=timedelta(minutes=settings.access_token_expire_minutes)
        )
        
        logger.info(f"User '{request.username}' logged in successfully")
        
        return TokenResponse(
            access_token=access_token,
            expires_in=settings.access_token_expire_minutes * 60  # Convert to seconds
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@router.post("/logout")
async def logout(token: Optional[str] = None) -> dict:
    """Logout endpoint.

    Args:
        token: Optional JWT token to invalidate

    Returns:
        Logout status
    """
    try:
        if token:
            # Add token to Redis blacklist
            cache_service = get_cache_service()
            # Store token in blacklist with TTL equal to token expiration
            await cache_service.set(
                f"blacklist:{token}",
                "1",
                ttl=settings.access_token_expire_minutes * 60
            )
            logger.info("Token added to blacklist")
        
        return {"status": "logged_out", "message": "Successfully logged out"}
    except Exception as e:
        logger.error(f"Logout failed: {e}")
        # Don't fail logout even if blacklisting fails
        return {"status": "logged_out", "message": "Logged out (blacklist update failed)"}


@router.post("/register")
async def register(request: LoginRequest) -> dict:
    """Register new user endpoint.

    Args:
        request: Registration request with username and password

    Returns:
        Registration status
    """
    try:
        # TODO: Implement user registration with database
        # 1. Check if username already exists
        # 2. Hash password
        # 3. Create user in database
        # 4. Return success
        
        if not request.username or not request.password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username and password required"
            )
        
        # Hash the password
        password_hash = hash_password(request.password)
        
        logger.info(f"User '{request.username}' registered successfully")
        
        return {
            "status": "registered",
            "message": f"User '{request.username}' registered successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )
