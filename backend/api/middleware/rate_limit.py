"""Rate limiting middleware."""

from datetime import datetime, timedelta
from typing import Dict


class RateLimitMiddleware:
    """Rate limiting middleware."""

    def __init__(self, requests_per_minute: int = 60):
        """Initialize rate limiting middleware.

        Args:
            requests_per_minute: Max requests per minute per user
        """
        self.requests_per_minute = requests_per_minute
        self.requests: Dict[str, list] = {}

    def check_rate_limit(self, user_id: str) -> bool:
        """Check if user has exceeded rate limit.

        Args:
            user_id: User ID

        Returns:
            True if within limit, False otherwise
        """
        now = datetime.now()
        minute_ago = now - timedelta(minutes=1)

        if user_id not in self.requests:
            self.requests[user_id] = []

        # Remove old requests
        self.requests[user_id] = [
            req_time for req_time in self.requests[user_id]
            if req_time > minute_ago
        ]

        if len(self.requests[user_id]) >= self.requests_per_minute:
            return False

        self.requests[user_id].append(now)
        return True
