"""Hybrid search service with metadata filtering.

Combines vector similarity search with metadata filtering
and optional SQL-based search for comprehensive retrieval.
"""

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

from services.embedding_service import EmbeddingService, get_embedding_service
from services.vector_store import VectorStoreService, get_vector_store_service

logger = logging.getLogger(__name__)


class SearchMode(str, Enum):
    """Search mode options."""
    VECTOR = "vector"          # Pure vector similarity
    METADATA = "metadata"      # Pure metadata filtering
    HYBRID = "hybrid"          # Combined vector + metadata
    KEYWORD = "keyword"        # Keyword-based (requires SQL)


@dataclass
class SearchFilter:
    """Search filter specification."""
    field: str
    operator: str  # eq, ne, gt, gte, lt, lte, in, contains
    value: Any
    
    def to_qdrant_filter(self) -> Dict[str, Any]:
        """Convert to Qdrant filter format."""
        if self.operator == "eq":
            return {self.field: self.value}
        elif self.operator in ("gt", "gte", "lt", "lte"):
            return {self.field: {self.operator: self.value}}
        elif self.operator == "in":
            return {self.field: {"$in": self.value}}
        else:
            return {self.field: self.value}


@dataclass
class SearchResult:
    """Unified search result."""
    id: str
    text: str
    score: float
    metadata: Dict[str, Any]
    source: str  # vector, metadata, or sql
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "score": self.score,
            "metadata": self.metadata,
            "source": self.source
        }


class HybridSearchService:
    """Service for hybrid search with metadata filtering.
    
    Features:
    - Vector similarity search
    - Metadata filtering
    - Combined hybrid search
    - Result re-ranking
    - Score normalization
    """

    _instance: Optional["HybridSearchService"] = None

    def __init__(
        self,
        vector_store: Optional[VectorStoreService] = None,
        embedding_service: Optional[EmbeddingService] = None,
        default_collection: str = "documents",
        rerank_results: bool = True,
        normalize_scores: bool = True
    ):
        """Initialize hybrid search service.

        Args:
            vector_store: Vector store service instance
            embedding_service: Embedding service instance
            default_collection: Default collection name
            rerank_results: Whether to re-rank results
            normalize_scores: Whether to normalize scores
        """
        self.vector_store = vector_store or get_vector_store_service()
        self.embedding_service = embedding_service or get_embedding_service()
        self.default_collection = default_collection
        self.rerank_results = rerank_results
        self.normalize_scores = normalize_scores

    @classmethod
    def get_instance(cls, **kwargs) -> "HybridSearchService":
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls(**kwargs)
        return cls._instance

    async def search(
        self,
        query: str,
        collection_name: Optional[str] = None,
        mode: SearchMode = SearchMode.HYBRID,
        filters: Optional[List[SearchFilter]] = None,
        limit: int = 10,
        score_threshold: Optional[float] = None,
        boost_recent: bool = False,
        date_field: str = "created_at"
    ) -> List[SearchResult]:
        """Perform hybrid search.

        Args:
            query: Search query
            collection_name: Vector collection name
            mode: Search mode
            filters: Metadata filters
            limit: Result limit
            score_threshold: Minimum score threshold
            boost_recent: Boost recent documents
            date_field: Field to use for recency boosting

        Returns:
            List of search results
        """
        collection_name = collection_name or self.default_collection
        
        if mode == SearchMode.VECTOR:
            results = await self._vector_search(
                query, collection_name, limit * 2, score_threshold
            )
        elif mode == SearchMode.METADATA:
            results = await self._metadata_search(
                collection_name, filters, limit
            )
        else:  # HYBRID
            results = await self._hybrid_search(
                query, collection_name, filters, limit * 2, score_threshold
            )
        
        # Apply metadata filters if in hybrid mode
        if filters and mode != SearchMode.METADATA:
            results = self._apply_filters(results, filters)
        
        # Boost recent documents
        if boost_recent:
            results = self._boost_recent(results, date_field)
        
        # Normalize scores
        if self.normalize_scores and results:
            results = self._normalize_scores(results)
        
        # Re-rank if enabled
        if self.rerank_results and len(results) > 1:
            results = await self._rerank(query, results)
        
        return results[:limit]

    async def _vector_search(
        self,
        query: str,
        collection_name: str,
        limit: int,
        score_threshold: Optional[float]
    ) -> List[SearchResult]:
        """Perform pure vector similarity search."""
        raw_results = await self.vector_store.search(
            query=query,
            collection_name=collection_name,
            limit=limit,
            score_threshold=score_threshold
        )
        
        return [
            SearchResult(
                id=r["id"],
                text=r["text"],
                score=r["score"],
                metadata=r.get("metadata", {}),
                source="vector"
            )
            for r in raw_results
        ]

    async def _metadata_search(
        self,
        collection_name: str,
        filters: Optional[List[SearchFilter]],
        limit: int
    ) -> List[SearchResult]:
        """Perform metadata-only search."""
        if not filters:
            return []
        
        # Convert filters to Qdrant format
        qdrant_filters = {}
        for f in filters:
            qdrant_filters.update(f.to_qdrant_filter())
        
        # Use a generic query for metadata search
        raw_results = await self.vector_store.search(
            query="",  # Empty query for metadata-only
            collection_name=collection_name,
            limit=limit,
            filters=qdrant_filters
        )
        
        return [
            SearchResult(
                id=r["id"],
                text=r["text"],
                score=1.0,  # Metadata matches have full score
                metadata=r.get("metadata", {}),
                source="metadata"
            )
            for r in raw_results
        ]

    async def _hybrid_search(
        self,
        query: str,
        collection_name: str,
        filters: Optional[List[SearchFilter]],
        limit: int,
        score_threshold: Optional[float]
    ) -> List[SearchResult]:
        """Perform hybrid vector + metadata search."""
        # Convert filters
        qdrant_filters = None
        if filters:
            qdrant_filters = {}
            for f in filters:
                qdrant_filters.update(f.to_qdrant_filter())
        
        raw_results = await self.vector_store.search(
            query=query,
            collection_name=collection_name,
            limit=limit,
            filters=qdrant_filters,
            score_threshold=score_threshold
        )
        
        return [
            SearchResult(
                id=r["id"],
                text=r["text"],
                score=r["score"],
                metadata=r.get("metadata", {}),
                source="hybrid"
            )
            for r in raw_results
        ]

    def _apply_filters(
        self,
        results: List[SearchResult],
        filters: List[SearchFilter]
    ) -> List[SearchResult]:
        """Apply metadata filters to results.

        Args:
            results: Search results
            filters: Metadata filters

        Returns:
            Filtered results
        """
        filtered = []
        
        for result in results:
            match = True
            for f in filters:
                value = result.metadata.get(f.field)
                
                if f.operator == "eq" and value != f.value:
                    match = False
                elif f.operator == "ne" and value == f.value:
                    match = False
                elif f.operator == "gt" and (value is None or value <= f.value):
                    match = False
                elif f.operator == "gte" and (value is None or value < f.value):
                    match = False
                elif f.operator == "lt" and (value is None or value >= f.value):
                    match = False
                elif f.operator == "lte" and (value is None or value > f.value):
                    match = False
                elif f.operator == "in" and value not in f.value:
                    match = False
                elif f.operator == "contains" and f.value not in str(value):
                    match = False
                
                if not match:
                    break
            
            if match:
                filtered.append(result)
        
        return filtered

    def _boost_recent(
        self,
        results: List[SearchResult],
        date_field: str,
        decay_rate: float = 0.1
    ) -> List[SearchResult]:
        """Boost scores for recent documents.
        
        Args:
            results: Search results
            date_field: Date field to use
            decay_rate: Score decay rate
            
        Returns:
            Results with boosted scores
        """
        from datetime import datetime
        
        now = datetime.utcnow()
        
        for result in results:
            date_value = result.metadata.get(date_field)
            if date_value:
                try:
                    if isinstance(date_value, str):
                        doc_date = datetime.fromisoformat(date_value.replace("Z", "+00:00"))
                    else:
                        doc_date = date_value
                    
                    days_old = (now - doc_date.replace(tzinfo=None)).days
                    recency_boost = 1.0 / (1.0 + decay_rate * days_old)
                    result.score *= (1.0 + recency_boost * 0.2)
                except Exception:
                    pass
        
        return sorted(results, key=lambda x: x.score, reverse=True)

    def _normalize_scores(
        self,
        results: List[SearchResult]
    ) -> List[SearchResult]:
        """Normalize scores to 0-1 range.
        
        Args:
            results: Search results
            
        Returns:
            Results with normalized scores
        """
        if not results:
            return results
        
        max_score = max(r.score for r in results)
        min_score = min(r.score for r in results)
        
        if max_score == min_score:
            for r in results:
                r.score = 1.0
        else:
            for r in results:
                r.score = (r.score - min_score) / (max_score - min_score)
        
        return results

    async def _rerank(
        self,
        query: str,
        results: List[SearchResult]
    ) -> List[SearchResult]:
        """Re-rank results using cross-encoder or LLM.
        
        Args:
            query: Original query
            results: Search results
            
        Returns:
            Re-ranked results
        """
        # Simple re-ranking based on query term overlap
        query_terms = set(query.lower().split())
        
        for result in results:
            text_terms = set(result.text.lower().split())
            overlap = len(query_terms & text_terms) / len(query_terms) if query_terms else 0
            result.score = result.score * 0.7 + overlap * 0.3
        
        return sorted(results, key=lambda x: x.score, reverse=True)

    async def multi_collection_search(
        self,
        query: str,
        collections: List[str],
        mode: SearchMode = SearchMode.HYBRID,
        filters: Optional[List[SearchFilter]] = None,
        limit_per_collection: int = 5,
        total_limit: int = 10
    ) -> List[SearchResult]:
        """Search across multiple collections.
        
        Args:
            query: Search query
            collections: List of collection names
            mode: Search mode
            filters: Metadata filters
            limit_per_collection: Results per collection
            total_limit: Total results limit
            
        Returns:
            Combined search results
        """
        all_results = []
        
        for collection in collections:
            results = await self.search(
                query=query,
                collection_name=collection,
                mode=mode,
                filters=filters,
                limit=limit_per_collection
            )
            
            # Add collection to metadata
            for r in results:
                r.metadata["_collection"] = collection
            
            all_results.extend(results)
        
        # Sort by score and limit
        all_results.sort(key=lambda x: x.score, reverse=True)
        return all_results[:total_limit]


def get_hybrid_search_service() -> HybridSearchService:
    """Get hybrid search service instance."""
    return HybridSearchService.get_instance()
