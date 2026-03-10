"""Search schemas."""

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class SearchRequest(BaseModel):
    """Search request schema."""

    query: str
    limit: int = 10
    filters: Optional[Dict[str, Any]] = None


class SearchResult(BaseModel):
    """Search result schema."""

    id: str
    title: str
    content: str
    score: float
    metadata: Optional[Dict[str, Any]] = None


class SearchResponse(BaseModel):
    """Search response schema."""

    results: List[SearchResult]
    total_count: int
