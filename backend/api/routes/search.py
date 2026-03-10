"""Search endpoints."""

import logging
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from services.hybrid_search import HybridSearchService, get_hybrid_search_service
from utils.langsmith_tracer import get_tracer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/search", tags=["search"])


class SearchRequest(BaseModel):
    """Search request model."""

    query: str
    limit: int = 10
    filters: Optional[Dict[str, Any]] = None
    search_type: str = "hybrid"  # hybrid, vector, keyword


class SearchResult(BaseModel):
    """Search result model."""
    
    id: str
    content: str
    score: float
    metadata: Optional[Dict[str, Any]] = None


class SearchResponse(BaseModel):
    """Search response model."""
    
    query: str
    results: List[SearchResult]
    count: int
    search_type: str


@router.post("/", response_model=SearchResponse)
async def search(request: SearchRequest) -> SearchResponse:
    """Perform hybrid search with metadata filtering.

    Args:
        request: Search request with query and filters

    Returns:
        Search results with scores and metadata

    Raises:
        HTTPException: If search fails
    """
    try:
        tracer = get_tracer()
        
        # Start trace
        trace_id = await tracer.start_trace(
            "search_query",
            {
                "query": request.query,
                "limit": request.limit,
                "search_type": request.search_type
            }
        )
        
        try:
            # Get hybrid search service
            search_service = get_hybrid_search_service()
            
            await tracer.log_event(trace_id, "search_started", {
                "filters": str(request.filters)[:100] if request.filters else None
            })
            
            # Import SearchMode
            from services.hybrid_search import SearchMode
            
            # Map search type to SearchMode
            mode_map = {
                "hybrid": SearchMode.HYBRID,
                "vector": SearchMode.VECTOR,
                "keyword": SearchMode.KEYWORD,
                "metadata": SearchMode.METADATA
            }
            search_mode = mode_map.get(request.search_type, SearchMode.HYBRID)
            
            # Perform search
            results = await search_service.search(
                query=request.query,
                mode=search_mode,
                filters=request.filters,
                limit=request.limit
            )
            
            # Convert results to response format
            search_results = [
                SearchResult(
                    id=result.get("id", ""),
                    content=result.get("content", ""),
                    score=result.get("score", 0.0),
                    metadata=result.get("metadata")
                )
                for result in results
            ]
            
            await tracer.log_event(trace_id, "search_completed", {
                "result_count": len(search_results)
            })
            
            logger.info(f"Search completed: {len(search_results)} results for query '{request.query}'")
            
            return SearchResponse(
                query=request.query,
                results=search_results,
                count=len(search_results),
                search_type=request.search_type
            )
            
        finally:
            await tracer.end_trace(trace_id)
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}"
        )


@router.get("/suggestions")
async def get_search_suggestions(query: str, limit: int = 5) -> Dict[str, List[str]]:
    """Get search query suggestions.

    Args:
        query: Partial query string
        limit: Maximum number of suggestions

    Returns:
        List of suggested queries
    """
    try:
        # TODO: Implement actual suggestion logic
        # This could use:
        # - Popular searches from cache
        # - Query history
        # - Autocomplete from vector store
        
        suggestions = [
            f"{query} tutorial",
            f"{query} best practices",
            f"{query} examples",
            f"how to {query}",
            f"{query} documentation"
        ][:limit]
        
        logger.info(f"Generated {len(suggestions)} suggestions for '{query}'")
        
        return {
            "query": query,
            "suggestions": suggestions
        }
        
    except Exception as e:
        logger.error(f"Failed to get suggestions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get suggestions"
        )
