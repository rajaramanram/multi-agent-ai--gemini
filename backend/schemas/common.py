"""Common schemas."""

from pydantic import BaseModel
from typing import Optional


class HealthStatus(BaseModel):
    """Health status schema."""

    status: str
    details: Optional[dict] = None
