"""Message model."""

from typing import Optional
from .base import BaseModel


class Message(BaseModel):
    """Message database model."""

    def __init__(
        self,
        conversation_id: str,
        content: str,
        role: str = "user",
        metadata: Optional[dict] = None
    ):
        """Initialize message.

        Args:
            conversation_id: Conversation ID
            content: Message content
            role: Message role (user/assistant)
            metadata: Optional metadata
        """
        super().__init__()
        self.conversation_id = conversation_id
        self.content = content
        self.role = role
        self.metadata = metadata or {}
