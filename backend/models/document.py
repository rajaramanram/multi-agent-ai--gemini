"""Document model."""

from typing import Optional, List
from .base import BaseModel


class Document(BaseModel):
    """Document database model."""

    def __init__(
        self,
        title: str,
        content: str,
        source: Optional[str] = None,
        metadata: Optional[dict] = None
    ):
        """Initialize document.

        Args:
            title: Document title
            content: Document content
            source: Document source/URL
            metadata: Optional metadata
        """
        super().__init__()
        self.title = title
        self.content = content
        self.source = source
        self.metadata = metadata or {}
        self.vector_id = None
