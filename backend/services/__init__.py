"""Services module for business logic and integrations.

This module provides core services for:
- Vector store operations (Qdrant)
- Caching (Redis)
- Text embeddings
- Hybrid search
- Summarization
- Citation building
- Follow-up question generation
"""

from services.cache_service import CacheService, cached, get_cache_service
from services.citation_builder import (
    Citation,
    CitationBuilder,
    CitationStyle,
    Source,
    create_citation_builder,
)
from services.embedding_service import EmbeddingService, get_embedding_service
from services.followup_generator import FollowUpGenerator, get_followup_generator
from services.hybrid_search import (
    HybridSearchService,
    SearchFilter,
    SearchMode,
    SearchResult,
    get_hybrid_search_service,
)
from services.summarization import (
    SummarizationService,
    SummaryResult,
    SummaryStyle,
    get_summarization_service,
)
from services.vector_store import VectorStoreService, get_vector_store_service

__all__ = [
    # Cache
    "CacheService",
    "get_cache_service",
    "cached",
    
    # Embeddings
    "EmbeddingService",
    "get_embedding_service",
    
    # Vector Store
    "VectorStoreService",
    "get_vector_store_service",
    
    # Hybrid Search
    "HybridSearchService",
    "get_hybrid_search_service",
    "SearchFilter",
    "SearchMode",
    "SearchResult",
    
    # Citation
    "CitationBuilder",
    "Citation",
    "CitationStyle",
    "Source",
    "create_citation_builder",
    
    # Follow-up
    "FollowUpGenerator",
    "get_followup_generator",
    
    # Summarization
    "SummarizationService",
    "get_summarization_service",
    "SummaryResult",
    "SummaryStyle",
]
