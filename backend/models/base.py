"""Base model class."""

from datetime import datetime


class BaseModel:
    """Base model class for all database models."""

    def __init__(self):
        """Initialize base model."""
        self.created_at = datetime.now()
        self.updated_at = datetime.now()

    def update(self) -> None:
        """Update modified timestamp."""
        self.updated_at = datetime.now()
