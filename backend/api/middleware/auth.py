"""JWT authentication middleware."""

from typing import Optional

import jwt
from fastapi import HTTPException, status


class JWTAuthMiddleware:
    """JWT authentication middleware."""

    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        """Initialize JWT middleware.

        Args:
            secret_key: Secret key for JWT
            algorithm: JWT algorithm
        """
        self.secret_key = secret_key
        self.algorithm = algorithm

    def verify_token(self, token: str) -> Optional[dict]:
        """Verify JWT token.

        Args:
            token: JWT token

        Returns:
            Token payload if valid, None otherwise
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.InvalidTokenError:
            return None
