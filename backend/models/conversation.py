"""Conversation model."""

from typing import List, Optional
from .base import BaseModel


class Conversation(BaseModel):
    """Conversation database model."""

    def __init__(self, user_id: str, title: Optional[str] = None):
        """Initialize conversation.

        Args:
            user_id: User ID
            title: Conversation title
        """
        super().__init__()
        self.user_id = user_id
        self.title = title or "New Conversation"
        self.messages = []
