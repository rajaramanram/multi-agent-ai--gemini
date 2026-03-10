"""CORS configuration middleware."""


class CORSMiddleware:
    """CORS configuration middleware."""

    def __init__(self, allowed_origins: list = None):
        """Initialize CORS middleware.

        Args:
            allowed_origins: List of allowed origins
        """
        self.allowed_origins = allowed_origins or ["*"]

    def is_allowed(self, origin: str) -> bool:
        """Check if origin is allowed.

        Args:
            origin: Request origin

        Returns:
            True if allowed, False otherwise
        """
        return "*" in self.allowed_origins or origin in self.allowed_origins
