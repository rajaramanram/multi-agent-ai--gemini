"""Text embedding service using sentence-transformers."""

import asyncio
from functools import lru_cache
from typing import List, Optional, Union

import numpy as np
from sentence_transformers import SentenceTransformer

from config.settings import settings


class EmbeddingService:
    """Service for generating text embeddings using sentence-transformers.
    
    Supports multiple embedding models with configurable parameters.
    Thread-safe for async operations.
    """

    _instance: Optional["EmbeddingService"] = None
    _model: Optional[SentenceTransformer] = None

    def __init__(
        self, 
        model_name: str = "all-MiniLM-L6-v2",
        device: str = "cpu",
        normalize_embeddings: bool = True,
        batch_size: int = 32
    ):
        """Initialize embedding service.

        Args:
            model_name: Embedding model name from sentence-transformers
            device: Device to run model on ('cpu', 'cuda', 'mps')
            normalize_embeddings: Whether to normalize embeddings
            batch_size: Default batch size for encoding
        """
        self.model_name = model_name
        self.device = device
        self.normalize_embeddings = normalize_embeddings
        self.batch_size = batch_size
        self._lock = asyncio.Lock()
        
        # Lazy load the model
        if EmbeddingService._model is None:
            EmbeddingService._model = SentenceTransformer(
                model_name, 
                device=device
            )
        
        self.model = EmbeddingService._model
        self.embedding_dimension = self.model.get_sentence_embedding_dimension()

    @classmethod
    def get_instance(cls, **kwargs) -> "EmbeddingService":
        """Get singleton instance of EmbeddingService.
        
        Returns:
            EmbeddingService singleton instance
        """
        if cls._instance is None:
            cls._instance = cls(**kwargs)
        return cls._instance

    def _encode_sync(
        self, 
        texts: Union[str, List[str]], 
        **kwargs
    ) -> np.ndarray:
        """Synchronous encoding method.
        
        Args:
            texts: Text or list of texts to encode
            **kwargs: Additional arguments for encode method
            
        Returns:
            Numpy array of embeddings
        """
        return self.model.encode(
            texts,
            normalize_embeddings=kwargs.get("normalize", self.normalize_embeddings),
            batch_size=kwargs.get("batch_size", self.batch_size),
            show_progress_bar=kwargs.get("show_progress", False),
            convert_to_numpy=True
        )

    async def embed_text(self, text: str) -> List[float]:
        """Embed single text asynchronously.

        Args:
            text: Text to embed

        Returns:
            Embedding vector as list of floats
        """
        async with self._lock:
            loop = asyncio.get_event_loop()
            embedding = await loop.run_in_executor(
                None, 
                lambda: self._encode_sync(text)
            )
            return embedding.tolist()

    async def embed_texts(
        self, 
        texts: List[str],
        batch_size: Optional[int] = None
    ) -> List[List[float]]:
        """Embed multiple texts asynchronously.

        Args:
            texts: List of texts to embed
            batch_size: Optional batch size override

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
            
        async with self._lock:
            loop = asyncio.get_event_loop()
            embeddings = await loop.run_in_executor(
                None,
                lambda: self._encode_sync(
                    texts, 
                    batch_size=batch_size or self.batch_size
                )
            )
            return embeddings.tolist()

    async def embed_query(self, query: str) -> List[float]:
        """Embed query text with query-specific prefix if supported.

        Args:
            query: Query text to embed

        Returns:
            Query embedding vector
        """
        # Some models use query prefixes for asymmetric search
        return await self.embed_text(query)

    async def embed_documents(
        self, 
        documents: List[str],
        batch_size: Optional[int] = None
    ) -> List[List[float]]:
        """Embed documents with document-specific processing.

        Args:
            documents: List of document texts
            batch_size: Optional batch size override

        Returns:
            List of document embeddings
        """
        return await self.embed_texts(documents, batch_size)

    def get_embedding_dimension(self) -> int:
        """Get the embedding dimension.
        
        Returns:
            Embedding vector dimension
        """
        return self.embedding_dimension

    async def compute_similarity(
        self, 
        embedding1: List[float], 
        embedding2: List[float]
    ) -> float:
        """Compute cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        # Cosine similarity
        similarity = np.dot(vec1, vec2) / (
            np.linalg.norm(vec1) * np.linalg.norm(vec2)
        )
        return float(similarity)

    async def rank_by_similarity(
        self,
        query_embedding: List[float],
        document_embeddings: List[List[float]],
        top_k: Optional[int] = None
    ) -> List[tuple[int, float]]:
        """Rank documents by similarity to query.
        
        Args:
            query_embedding: Query embedding vector
            document_embeddings: List of document embeddings
            top_k: Number of top results to return
            
        Returns:
            List of (index, score) tuples sorted by similarity
        """
        query_vec = np.array(query_embedding)
        doc_matrix = np.array(document_embeddings)
        
        # Compute cosine similarities
        similarities = np.dot(doc_matrix, query_vec) / (
            np.linalg.norm(doc_matrix, axis=1) * np.linalg.norm(query_vec)
        )
        
        # Get sorted indices
        sorted_indices = np.argsort(similarities)[::-1]
        
        if top_k:
            sorted_indices = sorted_indices[:top_k]
            
        return [(int(idx), float(similarities[idx])) for idx in sorted_indices]


# Factory function for dependency injection
def get_embedding_service() -> EmbeddingService:
    """Get embedding service instance.
    
    Returns:
        EmbeddingService instance
    """
    return EmbeddingService.get_instance()
