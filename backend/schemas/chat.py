"""Chat schemas."""

from pydantic import BaseModel
from typing import Optional, List


class ChatMessage(BaseModel):
    """Chat message schema."""

    content: str
    role: str = "user"


class ChatRequest(BaseModel):
    """Chat request schema."""

    message: str
    conversation_id: Optional[str] = None
    include_followups: bool = True


class ChatResponse(BaseModel):
    """Chat response schema."""

    message: str
    conversation_id: str
    citations: List[dict] = []
    followup_questions: List[str] = []
