"""Vector database configuration for Qdrant."""

import logging
from typing import Optional

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from config.settings import settings

logger = logging.getLogger(__name__)


class VectorDBConfig:
    """Vector database configuration for Qdrant."""

    def __init__(self, url: str, api_key: Optional[str] = None):
        """Initialize vector database config.

        Args:
            url: Qdrant server URL
            api_key: Optional API key for authentication
        """
        self.url = url
        self.api_key = api_key
        self._client: Optional[QdrantClient] = None
        logger.info(f"VectorDBConfig initialized with URL: {url}")

    def get_client(self) -> QdrantClient:
        """Get or create Qdrant client.
        
        Returns:
            QdrantClient instance
        """
        if self._client is None:
            try:
                self._client = QdrantClient(
                    url=self.url,
                    api_key=self.api_key,
                    timeout=60
                )
                logger.info("Qdrant client created successfully")
            except Exception as e:
                logger.error(f"Failed to create Qdrant client: {e}")
                raise
        return self._client

    async def health_check(self) -> bool:
        """Check Qdrant connection health.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            client = self.get_client()
            # Try to get collections to verify connection
            collections = client.get_collections()
            logger.info(f"Qdrant health check passed. Collections: {len(collections.collections)}")
            return True
        except Exception as e:
            logger.error(f"Qdrant health check failed: {e}")
            return False

    def create_collection(
        self,
        collection_name: str,
        vector_size: int,
        distance: Distance = Distance.COSINE
    ) -> bool:
        """Create a new collection if it doesn't exist.
        
        Args:
            collection_name: Name of the collection
            vector_size: Size of the embedding vectors
            distance: Distance metric (COSINE, EUCLID, DOT)
            
        Returns:
            True if created or already exists
        """
        try:
            client = self.get_client()
            
            # Check if collection exists
            collections = client.get_collections().collections
            collection_names = [col.name for col in collections]
            
            if collection_name in collection_names:
                logger.info(f"Collection '{collection_name}' already exists")
                return True
            
            # Create collection
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=distance
                )
            )
            logger.info(f"Created collection '{collection_name}' with vector size {vector_size}")
            return True
        except Exception as e:
            logger.error(f"Failed to create collection '{collection_name}': {e}")
            return False

    def close(self) -> None:
        """Close Qdrant client connection."""
        if self._client:
            self._client.close()
            logger.info("Qdrant client connection closed")


# Global instance
_vector_db_config: Optional[VectorDBConfig] = None


def get_vector_db() -> VectorDBConfig:
    """Get global vector database config instance.
    
    Returns:
        VectorDBConfig instance
    """
    global _vector_db_config
    if _vector_db_config is None:
        _vector_db_config = VectorDBConfig(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key
        )
    return _vector_db_config
