"""MCP (Model Context Protocol) client for external tool integration.

This client provides communication with MCP servers for web search
and other external tools following the MCP specification.
"""

import asyncio
import json
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urljoin

import httpx
from pydantic import BaseModel, Field

from config.settings import settings
from utils.circuit_breaker import CircuitBreaker, CircuitState

logger = logging.getLogger(__name__)


class MCPToolType(str, Enum):
    """MCP tool types."""
    WEB_SEARCH = "web_search"
    FILE_READ = "file_read"
    CODE_EXECUTE = "code_execute"
    CUSTOM = "custom"


class MCPRequest(BaseModel):
    """MCP request model."""
    tool: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    context: Optional[Dict[str, Any]] = None
    timeout: Optional[float] = None


class MCPResponse(BaseModel):
    """MCP response model."""
    success: bool
    tool: str
    result: Any = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


@dataclass
class SearchResult:
    """Web search result."""
    title: str
    url: str
    snippet: str
    score: float = 1.0
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "score": self.score,
            "metadata": self.metadata or {}
        }


class MCPClient:
    """Client for Model Context Protocol communication.
    
    Features:
    - Async HTTP communication with MCP servers
    - Circuit breaker for fault tolerance
    - Retry logic with exponential backoff
    - Connection pooling
    - Rate limiting support
    """

    def __init__(
        self,
        server_url: str,
        api_key: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        enable_circuit_breaker: bool = True
    ):
        """Initialize MCP client.

        Args:
            server_url: MCP server URL
            api_key: Optional API key for authentication
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts
            retry_delay: Base delay between retries
            enable_circuit_breaker: Enable circuit breaker pattern
        """
        self.server_url = server_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # HTTP client with connection pooling
        self._client: Optional[httpx.AsyncClient] = None
        
        # Circuit breaker
        self._circuit_breaker = CircuitBreaker(
            failure_threshold=5,
            recovery_timeout=60.0,
            half_open_max_calls=3
        ) if enable_circuit_breaker else None
        
        self._logger = logging.getLogger(f"mcp_client.{server_url}")

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client.
        
        Returns:
            Async HTTP client
        """
        if self._client is None or self._client.is_closed:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            self._client = httpx.AsyncClient(
                base_url=self.server_url,
                headers=headers,
                timeout=httpx.Timeout(self.timeout),
                limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
            )
        return self._client

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic.
        
        Args:
            method: HTTP method
            endpoint: API endpoint
            data: Request body
            params: Query parameters
            
        Returns:
            Response data
        """
        # Check circuit breaker
        if self._circuit_breaker and self._circuit_breaker.state == CircuitState.OPEN:
            raise ConnectionError("Circuit breaker is open - MCP server unavailable")
        
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                client = await self._get_client()
                
                if method.upper() == "GET":
                    response = await client.get(endpoint, params=params)
                elif method.upper() == "POST":
                    response = await client.post(endpoint, json=data, params=params)
                else:
                    raise ValueError(f"Unsupported method: {method}")
                
                response.raise_for_status()
                
                # Record success
                if self._circuit_breaker:
                    self._circuit_breaker.record_success()
                
                return response.json()
                
            except httpx.TimeoutException as e:
                last_error = f"Request timeout: {e}"
                self._logger.warning(f"Attempt {attempt + 1} timed out")
                
            except httpx.HTTPStatusError as e:
                last_error = f"HTTP error: {e.response.status_code}"
                self._logger.warning(f"Attempt {attempt + 1} HTTP error: {e}")
                
                # Don't retry on client errors
                if 400 <= e.response.status_code < 500:
                    break
                    
            except Exception as e:
                last_error = str(e)
                self._logger.error(f"Attempt {attempt + 1} failed: {e}")
            
            # Record failure
            if self._circuit_breaker:
                self._circuit_breaker.record_failure()
            
            # Wait before retry
            if attempt < self.max_retries - 1:
                await asyncio.sleep(self.retry_delay * (2 ** attempt))
        
        raise ConnectionError(f"MCP request failed after {self.max_retries} attempts: {last_error}")

    async def call_tool(
        self,
        tool_name: str,
        **kwargs
    ) -> MCPResponse:
        """Call MCP tool.

        Args:
            tool_name: Name of the tool to call
            **kwargs: Tool arguments

        Returns:
            MCPResponse with results
        """
        try:
            request = MCPRequest(
                tool=tool_name,
                parameters=kwargs
            )
            
            result = await self._make_request(
                method="POST",
                endpoint="/tools/call",
                data=request.dict()
            )
            
            return MCPResponse(
                success=True,
                tool=tool_name,
                result=result.get("result"),
                metadata=result.get("metadata", {})
            )
            
        except Exception as e:
            self._logger.error(f"Tool call failed: {e}")
            return MCPResponse(
                success=False,
                tool=tool_name,
                error=str(e)
            )

    async def web_search(
        self,
        query: str,
        limit: int = 10,
        safe_search: bool = True,
        language: str = "en",
        region: Optional[str] = None
    ) -> List[SearchResult]:
        """Perform web search via MCP.

        Args:
            query: Search query
            limit: Maximum results
            safe_search: Enable safe search filtering
            language: Search language
            region: Search region

        Returns:
            List of search results
        """
        try:
            result = await self._make_request(
                method="POST",
                endpoint="/tools/web_search",
                data={
                    "query": query,
                    "limit": limit,
                    "safe_search": safe_search,
                    "language": language,
                    "region": region
                }
            )
            
            # MCP server returns {success, tool, result: [...]}
            # Extract the actual results array
            results_data = result.get("result", [])
            
            results = []
            for item in results_data:
                results.append(SearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    snippet=item.get("snippet", ""),
                    score=item.get("score", 1.0),
                    metadata=item.get("metadata")
                ))
            
            self._logger.info(f"Web search returned {len(results)} results for: {query}")
            return results
            
        except Exception as e:
            self._logger.error(f"Web search failed: {e}")
            return []

    async def fetch_webpage(
        self,
        url: str,
        extract_text: bool = True,
        max_length: Optional[int] = 10000
    ) -> Dict[str, Any]:
        """Fetch and extract content from a webpage.
        
        Args:
            url: URL to fetch
            extract_text: Extract text content
            max_length: Maximum content length
            
        Returns:
            Webpage content and metadata
        """
        try:
            result = await self._make_request(
                method="POST",
                endpoint="/fetch",
                data={
                    "url": url,
                    "extract_text": extract_text,
                    "max_length": max_length
                }
            )
            
            return {
                "url": url,
                "title": result.get("title", ""),
                "content": result.get("content", ""),
                "metadata": result.get("metadata", {})
            }
            
        except Exception as e:
            self._logger.error(f"Webpage fetch failed: {e}")
            return {"url": url, "error": str(e)}

    async def list_tools(self) -> List[Dict[str, Any]]:
        """List available MCP tools.
        
        Returns:
            List of tool descriptions
        """
        try:
            result = await self._make_request(
                method="GET",
                endpoint="/tools"
            )
            return result.get("tools", [])
            
        except Exception as e:
            self._logger.error(f"Failed to list tools: {e}")
            return []

    async def health_check(self) -> bool:
        """Check MCP server health.
        
        Returns:
            True if server is healthy
        """
        try:
            result = await self._make_request(
                method="GET",
                endpoint="/health"
            )
            return result.get("status") == "healthy"
            
        except Exception:
            return False

    async def close(self) -> None:
        """Close HTTP client connections."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def __aenter__(self):
        """Async context manager enter."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()


# Singleton instance management
_mcp_client: Optional[MCPClient] = None


def get_mcp_client() -> MCPClient:
    """Get MCP client singleton.
    
    Returns:
        MCPClient instance
    """
    global _mcp_client
    
    if _mcp_client is None:
        if not settings.mcp_server_url:
            raise ValueError("MCP_SERVER_URL not configured")
        
        _mcp_client = MCPClient(
            server_url=settings.mcp_server_url,
            api_key=settings.mcp_api_key
        )
    
    return _mcp_client


async def shutdown_mcp_client() -> None:
    """Shutdown MCP client."""
    global _mcp_client
    if _mcp_client:
        await _mcp_client.close()
        _mcp_client = None
