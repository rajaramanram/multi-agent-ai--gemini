"""MCP Web Search Server using Tavily API."""
import os
import sys
from pathlib import Path

# Add backend to path for imports
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / "backend" / ".env"
load_dotenv(env_path)

# Try to import tavily
try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False
    print("Warning: tavily-python not installed. Install with: pip install tavily-python")

app = FastAPI(title="MCP Web Search Server", version="1.0.0")

# Initialize Tavily client
tavily_api_key = os.getenv("TAVILY_API_KEY")
if not tavily_api_key:
    print("Warning: TAVILY_API_KEY not found in environment")
    tavily_client = None
elif TAVILY_AVAILABLE:
    tavily_client = TavilyClient(api_key=tavily_api_key)
else:
    tavily_client = None


class SearchRequest(BaseModel):
    """Search request model."""
    query: str
    limit: int = 10
    safe_search: bool = True
    language: str = "en"
    region: Optional[str] = None


class SearchResult(BaseModel):
    """Search result model."""
    title: str
    url: str
    snippet: str
    score: float = 1.0


class SearchResponse(BaseModel):
    """Search response model."""
    success: bool
    tool: str
    result: List[SearchResult]
    error: Optional[str] = None


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "tavily_available": TAVILY_AVAILABLE and tavily_client is not None
    }


@app.post("/tools/web_search", response_model=SearchResponse)
async def web_search(request: SearchRequest):
    """Perform web search using Tavily."""
    if not TAVILY_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Tavily client not available. Install tavily-python package."
        )
    
    if not tavily_client:
        raise HTTPException(
            status_code=503,
            detail="Tavily API key not configured"
        )
    
    try:
        # Perform search using Tavily
        response = tavily_client.search(
            query=request.query,
            max_results=request.limit,
            search_depth="basic"
        )
        
        # Convert to our format
        results = []
        for item in response.get("results", []):
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                snippet=item.get("content", ""),
                score=item.get("score", 1.0)
            ))
        
        return SearchResponse(
            success=True,
            tool="web_search",
            result=results
        )
    
    except Exception as e:
        return SearchResponse(
            success=False,
            tool="web_search",
            result=[],
            error=str(e)
        )


@app.get("/tools")
async def list_tools():
    """List available tools."""
    return {
        "tools": [
            {
                "name": "web_search",
                "description": "Search the web using Tavily API",
                "parameters": {
                    "query": "string (required)",
                    "limit": "integer (optional, default: 10)",
                    "safe_search": "boolean (optional, default: true)"
                }
            }
        ]
    }


if __name__ == "__main__":
    print("Starting MCP Web Search Server on http://localhost:8001")
    print(f"Tavily API Key configured: {bool(tavily_api_key)}")
    print(f"Tavily client available: {TAVILY_AVAILABLE and tavily_client is not None}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )
