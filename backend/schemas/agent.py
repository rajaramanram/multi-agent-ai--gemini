"""Agent schemas."""

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class AgentRequest(BaseModel):
    """Agent request schema."""

    query: str
    agent_names: List[str]
    context: Optional[Dict[str, Any]] = None


class AgentResponse(BaseModel):
    """Agent response schema."""

    results: List[Dict[str, Any]]
    execution_type: str
