"""Cache model."""

from typing import Optional
from .base import BaseModel


class Cache(BaseModel):
    """Cache entry model."""

    def __init__(self, key: str, value: str, ttl: Optional[int] = None):
        """Initialize cache entry.

        Args:
            key: Cache key
            value: Cached value
            ttl: Time to live in seconds
        """
        super().__init__()
        self.key = key
        self.value = value
        self.ttl = ttl
