"""Vector store service for Qdrant operations."""

import asyncio
import hashlib
import logging
from typing import Any, Dict, List, Optional, Union
from uuid import uuid4

from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    Range,
    UpdateStatus,
    VectorParams,
)

from config.settings import settings
from services.embedding_service import EmbeddingService, get_embedding_service

logger = logging.getLogger(__name__)


class VectorStoreService:
    """Service for vector store operations using Qdrant.
    
    Provides async-compatible interface for vector storage, retrieval,
    and semantic search operations.
    """

    _instance: Optional["VectorStoreService"] = None

    def __init__(
        self, 
        qdrant_url: str, 
        api_key: Optional[str] = None,
        embedding_service: Optional[EmbeddingService] = None,
        default_collection: str = "documents"
    ):
        """Initialize vector store service.

        Args:
            qdrant_url: Qdrant server URL
            api_key: Optional API key for Qdrant Cloud
            embedding_service: Embedding service instance
            default_collection: Default collection name
        """
        self.qdrant_url = qdrant_url
        self.api_key = api_key
        self.default_collection = default_collection
        
        # Initialize Qdrant client
        self.client = QdrantClient(
            url=qdrant_url,
            api_key=api_key,
            timeout=30.0
        )
        
        # Initialize embedding service
        self.embedding_service = embedding_service or get_embedding_service()
        self._lock = asyncio.Lock()

    @classmethod
    def get_instance(cls, **kwargs) -> "VectorStoreService":
        """Get singleton instance.
        
        Returns:
            VectorStoreService singleton instance
        """
        if cls._instance is None:
            cls._instance = cls(
                qdrant_url=kwargs.get("qdrant_url", settings.qdrant_url),
                api_key=kwargs.get("api_key", settings.qdrant_api_key),
                **{k: v for k, v in kwargs.items() if k not in ["qdrant_url", "api_key"]}
            )
        return cls._instance

    async def create_collection(
        self,
        collection_name: str,
        vector_size: Optional[int] = None,
        distance: Distance = Distance.COSINE,
        on_disk: bool = False
    ) -> bool:
        """Create a new collection.

        Args:
            collection_name: Name of the collection
            vector_size: Vector dimension (auto-detected if not provided)
            distance: Distance metric (COSINE, EUCLID, DOT)
            on_disk: Whether to store vectors on disk

        Returns:
            True if successful
        """
        try:
            if vector_size is None:
                vector_size = self.embedding_service.get_embedding_dimension()
            
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=distance,
                    on_disk=on_disk
                )
            )
            logger.info(f"Created collection: {collection_name}")
            return True
        except UnexpectedResponse as e:
            if "already exists" in str(e):
                logger.info(f"Collection {collection_name} already exists")
                return True
            logger.error(f"Failed to create collection: {e}")
            raise

    async def collection_exists(self, collection_name: str) -> bool:
        """Check if collection exists.
        
        Args:
            collection_name: Collection name
            
        Returns:
            True if collection exists
        """
        try:
            collections = self.client.get_collections().collections
            return any(c.name == collection_name for c in collections)
        except Exception as e:
            logger.error(f"Failed to check collection: {e}")
            return False

    async def ensure_collection(
        self,
        collection_name: str,
        vector_size: Optional[int] = None
    ) -> bool:
        """Ensure collection exists, create if not.
        
        Args:
            collection_name: Collection name
            vector_size: Vector dimension
            
        Returns:
            True if collection exists or was created
        """
        if not await self.collection_exists(collection_name):
            return await self.create_collection(collection_name, vector_size)
        return True

    def _generate_point_id(self, text: str, metadata: Dict = None) -> str:
        """Generate deterministic point ID from content.
        
        Args:
            text: Document text
            metadata: Optional metadata
            
        Returns:
            Unique point ID
        """
        content = text + str(metadata or {})
        return hashlib.md5(content.encode()).hexdigest()

    async def add_documents(
        self,
        documents: List[Dict[str, Any]],
        collection_name: Optional[str] = None,
        batch_size: int = 100
    ) -> List[str]:
        """Add documents to collection.

        Args:
            documents: List of dicts with 'text' and optional 'metadata'
            collection_name: Target collection name
            batch_size: Batch size for upsert operations

        Returns:
            List of document IDs
        """
        collection_name = collection_name or self.default_collection
        await self.ensure_collection(collection_name)
        
        # Extract texts for embedding
        texts = [doc["text"] for doc in documents]
        
        # Generate embeddings
        embeddings = await self.embedding_service.embed_texts(texts)
        
        # Create points
        points = []
        ids = []
        
        for doc, embedding in zip(documents, embeddings):
            point_id = doc.get("id") or self._generate_point_id(
                doc["text"], 
                doc.get("metadata")
            )
            ids.append(point_id)
            
            payload = {
                "text": doc["text"],
                "metadata": doc.get("metadata", {}),
                **doc.get("metadata", {})  # Flatten metadata for filtering
            }
            
            points.append(PointStruct(
                id=point_id,
                vector=embedding,
                payload=payload
            ))
        
        # Batch upsert
        for i in range(0, len(points), batch_size):
            batch = points[i:i + batch_size]
            result = self.client.upsert(
                collection_name=collection_name,
                points=batch
            )
            if result.status != UpdateStatus.COMPLETED:
                logger.warning(f"Upsert batch {i//batch_size} status: {result.status}")
        
        logger.info(f"Added {len(documents)} documents to {collection_name}")
        return ids

    async def add_vectors(
        self,
        collection_name: str,
        vectors: List[List[float]],
        payloads: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> bool:
        """Add pre-computed vectors to collection.

        Args:
            collection_name: Collection name
            vectors: List of vectors
            payloads: List of payloads

        Returns:
            True if successful
        """
        await self.ensure_collection(collection_name)
        
        points = []
        for i, (vector, payload) in enumerate(zip(vectors, payloads)):
            point_id = ids[i] if ids else str(uuid4())
            points.append(PointStruct(
                id=point_id,
                vector=vector,
                payload=payload
            ))
        
        result = self.client.upsert(
            collection_name=collection_name,
            points=points
        )
        
        return result.status == UpdateStatus.COMPLETED

    def _build_filter(self, filters: Dict[str, Any]) -> Optional[Filter]:
        """Build Qdrant filter from dict.
        
        Args:
            filters: Filter dictionary
            
        Returns:
            Qdrant Filter object
        """
        if not filters:
            return None
            
        conditions = []
        
        for key, value in filters.items():
            if isinstance(value, dict):
                # Range filter
                if "gte" in value or "lte" in value or "gt" in value or "lt" in value:
                    conditions.append(FieldCondition(
                        key=key,
                        range=Range(**value)
                    ))
            else:
                # Exact match
                conditions.append(FieldCondition(
                    key=key,
                    match=MatchValue(value=value)
                ))
        
        return Filter(must=conditions) if conditions else None

    async def search(
        self,
        query: str,
        collection_name: Optional[str] = None,
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Semantic search with optional filtering.

        Args:
            query: Search query text
            collection_name: Collection to search
            limit: Maximum results
            filters: Metadata filters
            score_threshold: Minimum similarity score

        Returns:
            List of search results with scores
        """
        collection_name = collection_name or self.default_collection
        
        # Embed query
        query_vector = await self.embedding_service.embed_query(query)
        
        # Build filter
        qdrant_filter = self._build_filter(filters)
        
        # Search with fallback for different client versions
        try:
            if hasattr(self.client, 'search'):
                results = self.client.search(
                    collection_name=collection_name,
                    query_vector=query_vector,
                    query_filter=qdrant_filter,
                    limit=limit,
                    score_threshold=score_threshold
                )
            else:
                # Use newer query_points API if search is unavailable
                response = self.client.query_points(
                    collection_name=collection_name,
                    query=query_vector,
                    query_filter=qdrant_filter,
                    limit=limit,
                    score_threshold=score_threshold
                )
                results = response.points
        except Exception as e:
            logger.error(f"Search failed: {e}")
            # Try query_points as a last resort if it failed due to method name
            try:
                response = self.client.query_points(
                    collection_name=collection_name,
                    query=query_vector,
                    query_filter=qdrant_filter,
                    limit=limit,
                    score_threshold=score_threshold
                )
                results = response.points
            except Exception as e2:
                logger.error(f"Fallback search also failed: {e2}")
                return []
        
        return [
            {
                "id": str(result.id),
                "score": getattr(result, 'score', 0),
                "text": result.payload.get("text", "") if hasattr(result, 'payload') else "",
                "metadata": result.payload.get("metadata", {}) if hasattr(result, 'payload') else {},
                "payload": result.payload if hasattr(result, 'payload') else {}
            }
            for result in results
        ]

    async def search_by_vector(
        self,
        query_vector: List[float],
        collection_name: str,
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search using pre-computed vector.
        
        Args:
            query_vector: Query embedding vector
            collection_name: Collection name
            limit: Result limit
            filters: Metadata filters
            
        Returns:
            Search results
        """
        qdrant_filter = self._build_filter(filters)
        
        results = self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            query_filter=qdrant_filter,
            limit=limit
        )
        
        return [
            {
                "id": str(result.id),
                "score": result.score,
                "text": result.payload.get("text", ""),
                "metadata": result.payload.get("metadata", {}),
                "payload": result.payload
            }
            for result in results
        ]

    async def get_document(
        self,
        document_id: str,
        collection_name: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Get document by ID.
        
        Args:
            document_id: Document ID
            collection_name: Collection name
            
        Returns:
            Document data or None
        """
        collection_name = collection_name or self.default_collection
        
        try:
            results = self.client.retrieve(
                collection_name=collection_name,
                ids=[document_id]
            )
            if results:
                return {
                    "id": str(results[0].id),
                    "text": results[0].payload.get("text", ""),
                    "metadata": results[0].payload.get("metadata", {}),
                    "payload": results[0].payload
                }
        except Exception as e:
            logger.error(f"Failed to get document: {e}")
        
        return None

    async def delete_documents(
        self,
        document_ids: List[str],
        collection_name: Optional[str] = None
    ) -> bool:
        """Delete documents by IDs.
        
        Args:
            document_ids: List of document IDs
            collection_name: Collection name
            
        Returns:
            True if successful
        """
        collection_name = collection_name or self.default_collection
        
        try:
            self.client.delete(
                collection_name=collection_name,
                points_selector=document_ids
            )
            return True
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            return False

    async def delete_collection(self, collection_name: str) -> bool:
        """Delete collection.

        Args:
            collection_name: Collection name

        Returns:
            True if successful
        """
        try:
            self.client.delete_collection(collection_name=collection_name)
            logger.info(f"Deleted collection: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete collection: {e}")
            return False

    async def get_collection_info(
        self,
        collection_name: str
    ) -> Optional[Dict[str, Any]]:
        """Get collection information.
        
        Args:
            collection_name: Collection name
            
        Returns:
            Collection info dict
        """
        try:
            info = self.client.get_collection(collection_name)
            return {
                "name": collection_name,
                "vectors_count": info.vectors_count,
                "points_count": info.points_count,
                "status": info.status.value,
                "config": {
                    "size": info.config.params.vectors.size,
                    "distance": info.config.params.vectors.distance.value
                }
            }
        except Exception as e:
            logger.error(f"Failed to get collection info: {e}")
            return None


# Factory function for dependency injection
def get_vector_store_service() -> VectorStoreService:
    """Get vector store service instance.
    
    Returns:
        VectorStoreService instance
    """
    return VectorStoreService.get_instance()
