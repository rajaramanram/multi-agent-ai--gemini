"""Request/response logging middleware."""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class LoggingMiddleware:
    """Middleware for request/response logging."""

    def __init__(self, log_level: int = logging.INFO):
        """Initialize logging middleware.

        Args:
            log_level: Logging level
        """
        self.log_level = log_level

    def log_request(self, method: str, path: str, user_id: Optional[str] = None) -> None:
        """Log incoming request.

        Args:
            method: HTTP method
            path: Request path
            user_id: Optional user ID
        """
        logger.log(self.log_level, f"Request: {method} {path} from user {user_id}")

    def log_response(
        self,
        method: str,
        path: str,
        status_code: int,
        response_time: float
    ) -> None:
        """Log outgoing response.

        Args:
            method: HTTP method
            path: Request path
            status_code: HTTP status code
            response_time: Response time in seconds
        """
        logger.log(
            self.log_level,
            f"Response: {method} {path} - {status_code} ({response_time:.2f}s)"
        )
