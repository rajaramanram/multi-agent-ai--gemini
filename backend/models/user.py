"""User model."""

from .base import BaseModel


class User(BaseModel):
    """User database model."""

    def __init__(self, username: str, email: str, password_hash: str):
        """Initialize user.

        Args:
            username: Username
            email: Email address
            password_hash: Hashed password
        """
        super().__init__()
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.is_active = True
