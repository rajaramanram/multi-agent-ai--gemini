"""Web Search agent implementation (Tool 5).

This agent handles web search queries using the MCP protocol
to fetch real-time information from the internet.
"""

import logging
from datetime import datetime
from typing import Any, AsyncGenerator, Dict, List, Optional
from urllib.parse import urlparse

from langchain_core.messages import HumanMessage, SystemMessage

from agents.base_agent import (
    AgentContext,
    AgentResponse,
    AgentStatus,
    BaseAgent,
)
from config.llm import LLMConfig, get_llm
from config.settings import settings
from services.cache_service import CacheService, get_cache_service
from utils.mcp_client import MCPClient, SearchResult, get_mcp_client

logger = logging.getLogger(__name__)


# System prompt for web search agent
WEB_SEARCH_PROMPT = """You are a research assistant with access to real-time web search.
Your role is to help users find current information from the internet.

IMPORTANT GUIDELINES:
1. Always cite your sources with URLs
2. Distinguish between facts and opinions
3. Note when information might be outdated
4. Synthesize information from multiple sources when available
5. Be transparent about the limitations of web search
6. Flag potentially unreliable sources

When presenting search results:
1. Summarize key findings first
2. Provide relevant quotes with attribution
3. List source URLs for verification
4. Note any conflicting information across sources

Search Query: {query}
"""


class WebSearchAgent(BaseAgent):
    """Web Search agent using MCP protocol.

    This is Tool 5: Web Search Agent for real-time internet search.
    
    Features:
    - Real-time web search via MCP
    - Source citation and URL extraction
    - Content summarization
    - Multi-source synthesis
    - Safe search filtering
    - Result caching
    """

    def __init__(
        self,
        mcp_client: Optional[MCPClient] = None,
        llm_config: Optional[LLMConfig] = None,
        cache_service: Optional[CacheService] = None,
        enable_cache: bool = True,
        cache_ttl: int = 900,  # 15 minutes for web content
        max_results: int = 10,
        safe_search: bool = True,
        fetch_content: bool = True,
        max_content_length: int = 5000,
        **kwargs
    ):
        """Initialize the Web Search agent.
        
        Args:
            mcp_client: MCP client for web search
            llm_config: LLM configuration
            cache_service: Cache service
            enable_cache: Whether to cache results
            cache_ttl: Cache TTL in seconds
            max_results: Maximum search results
            safe_search: Enable safe search filtering
            fetch_content: Whether to fetch full page content
            max_content_length: Maximum content length per page
            **kwargs: Additional BaseAgent arguments
        """
        super().__init__(
            name="Web Search Agent",
            description="Agent for searching the web and retrieving current information",
            **kwargs
        )
        
        self.mcp_client = mcp_client
        self.llm_config = llm_config or LLMConfig()
        self.cache_service = cache_service
        self.enable_cache = enable_cache
        self.cache_ttl = cache_ttl
        self.max_results = max_results
        self.safe_search = safe_search
        self.fetch_content = fetch_content
        self.max_content_length = max_content_length
        
        self._llm = None

    async def initialize(self) -> None:
        """Initialize agent resources."""
        await super().initialize()
        
        # Initialize MCP client
        if self.mcp_client is None:
            try:
                self.mcp_client = get_mcp_client()
            except ValueError as e:
                self._logger.warning(f"MCP client not available: {e}")
        
        # Initialize cache service
        if self.cache_service is None and self.enable_cache:
            self.cache_service = get_cache_service()
        
        # Initialize LLM
        self._llm = self.llm_config.get_llm()
        
        self._logger.info("Web Search agent initialized")

    async def _search_web(self, query: str) -> List[SearchResult]:
        """Perform web search.
        
        Args:
            query: Search query
            
        Returns:
            List of search results
        """
        if self.mcp_client is None:
            self._logger.error("MCP client not initialized")
            return []
        
        try:
            results = await self.mcp_client.web_search(
                query=query,
                limit=self.max_results,
                safe_search=self.safe_search
            )
            return results
        except Exception as e:
            self._logger.error(f"Web search failed: {e}")
            return []

    async def _fetch_page_content(
        self,
        url: str
    ) -> Optional[Dict[str, Any]]:
        """Fetch content from a webpage.
        
        Args:
            url: URL to fetch
            
        Returns:
            Page content and metadata
        """
        if self.mcp_client is None:
            return None
        
        try:
            return await self.mcp_client.fetch_webpage(
                url=url,
                extract_text=True,
                max_length=self.max_content_length
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch {url}: {e}")
            return None

    async def _process_impl(
        self,
        query: str,
        context: AgentContext
    ) -> AgentResponse:
        """Process web search query.

        Args:
            query: Input query string
            context: Agent context

        Returns:
            AgentResponse with results
        """
        # Check cache
        cache_key = f"web_search:{hash(query)}"
        if self.enable_cache and self.cache_service:
            cached = await self.cache_service.get(cache_key)
            if cached:
                self._logger.info("Returning cached web search result")
                return AgentResponse(
                    agent_name=self.name,
                    query=query,
                    response=cached["response"],
                    status=AgentStatus.SUCCESS,
                    sources=cached.get("sources", []),
                    citations=cached.get("citations", []),
                    metadata={"cached": True}
                )
        
        # Perform web search
        search_results = await self._search_web(query)
        
        if not search_results:
            return AgentResponse(
                agent_name=self.name,
                query=query,
                response="I couldn't find any web results for your query. Please try rephrasing or check if the MCP server is available.",
                status=AgentStatus.SUCCESS,
                metadata={"results_count": 0}
            )
        
        # Optionally fetch full content
        enriched_results = []
        if self.fetch_content:
            for result in search_results[:5]:  # Limit full fetch to top 5
                content = await self._fetch_page_content(result.url)
                enriched_results.append({
                    "search_result": result,
                    "full_content": content
                })
        else:
            enriched_results = [
                {"search_result": r, "full_content": None}
                for r in search_results
            ]
        
        # Build context for LLM
        search_context = self._format_search_results(enriched_results)
        
        # Generate response using LLM
        response_text = await self._generate_response(query, search_context)
        
        # Build sources and citations
        sources = self._build_sources(search_results)
        citations = self._build_citations(search_results)
        
        response = AgentResponse(
            agent_name=self.name,
            query=query,
            response=response_text,
            status=AgentStatus.SUCCESS,
            sources=sources,
            citations=citations,
            metadata={
                "results_count": len(search_results),
                "fetched_content": self.fetch_content,
                "search_timestamp": datetime.utcnow().isoformat()
            }
        )
        
        # Cache response
        if self.enable_cache and self.cache_service:
            await self.cache_service.set(
                cache_key,
                {
                    "response": response_text,
                    "sources": sources,
                    "citations": citations
                },
                ttl=self.cache_ttl
            )
        
        return response

    def _format_search_results(
        self,
        results: List[Dict[str, Any]]
    ) -> str:
        """Format search results for LLM context.
        
        Args:
            results: Enriched search results
            
        Returns:
            Formatted context string
        """
        parts = []
        
        for i, item in enumerate(results, 1):
            result = item["search_result"]
            content = item.get("full_content")
            
            part = f"""
[{i}] {result.title}
URL: {result.url}
Snippet: {result.snippet}
"""
            if content and content.get("content"):
                # Include truncated full content
                full_text = content["content"][:1500]
                part += f"Full Content (excerpt):\n{full_text}\n"
            
            parts.append(part)
        
        return "\n---\n".join(parts)

    async def _generate_response(
        self,
        query: str,
        search_context: str
    ) -> str:
        """Generate response using LLM.
        
        Args:
            query: User query
            search_context: Formatted search results
            
        Returns:
            Generated response
        """
        system_prompt = WEB_SEARCH_PROMPT.format(query=query)
        
        user_prompt = f"""Based on the following web search results, please answer my question.

SEARCH RESULTS:
{search_context}

QUESTION: {query}

Please provide a comprehensive answer based on the search results. Include:
1. A direct answer to the question
2. Supporting information from the sources
3. Source citations in [1], [2] format
4. Any important caveats or conflicting information"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = await self._llm.ainvoke(messages)
        return response.content

    def _build_sources(
        self,
        results: List[SearchResult]
    ) -> List[Dict[str, Any]]:
        """Build source list from search results.
        
        Args:
            results: Search results
            
        Returns:
            List of source dicts
        """
        sources = []
        for i, result in enumerate(results, 1):
            domain = urlparse(result.url).netloc
            sources.append({
                "index": i,
                "title": result.title,
                "url": result.url,
                "domain": domain,
                "snippet": result.snippet[:200]
            })
        return sources

    def _build_citations(
        self,
        results: List[SearchResult]
    ) -> List[Dict[str, Any]]:
        """Build citation list from search results.
        
        Args:
            results: Search results
            
        Returns:
            List of citations
        """
        citations = []
        for i, result in enumerate(results, 1):
            citations.append({
                "index": i,
                "title": result.title,
                "url": result.url,
                "accessed": datetime.utcnow().isoformat()
            })
        return citations

    async def process_stream(
        self,
        query: str,
        context: Optional[AgentContext] = None
    ) -> AsyncGenerator[str, None]:
        """Process query with streaming response.
        
        Args:
            query: Input query
            context: Optional context
            
        Yields:
            Response chunks
        """
        if context is None:
            context = AgentContext()
        
        # Search results need to be gathered first
        yield "🔍 Searching the web...\n\n"
        
        search_results = await self._search_web(query)
        
        if not search_results:
            yield "No results found. Please try a different query."
            return
        
        yield f"Found {len(search_results)} results. Analyzing...\n\n"
        
        # Format context
        enriched_results = [
            {"search_result": r, "full_content": None}
            for r in search_results
        ]
        search_context = self._format_search_results(enriched_results)
        
        # Stream LLM response
        system_prompt = WEB_SEARCH_PROMPT.format(query=query)
        user_prompt = f"""Based on the following web search results, please answer my question.

SEARCH RESULTS:
{search_context}

QUESTION: {query}"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        async for chunk in self._llm.astream(messages):
            if hasattr(chunk, "content") and chunk.content:
                yield chunk.content
        
        # Add sources at the end
        yield "\n\n**Sources:**\n"
        for i, result in enumerate(search_results[:5], 1):
            yield f"{i}. [{result.title}]({result.url})\n"

    def can_handle(self, query: str, context: Optional[AgentContext] = None) -> float:
        """Determine confidence for handling query.
        
        Args:
            query: Input query
            context: Optional context
            
        Returns:
            Confidence score 0.0-1.0
        """
        # Base confidence
        confidence = 0.3
        query_lower = query.lower()
        
        # Strong web search indicators
        web_keywords = ["search", "google", "find online", "look up", "web",
                       "internet", "website", "latest", "current", "today",
                       "recent", "news", "trending"]
        if any(kw in query_lower for kw in web_keywords):
            confidence += 0.5
        
        # Questions about current events
        current_keywords = ["what is happening", "latest news", "recent updates",
                          "current price", "today's", "right now"]
        if any(kw in query_lower for kw in current_keywords):
            confidence += 0.3
        
        # Questions that likely need real-time data
        realtime_indicators = ["stock price", "weather", "score", "election",
                              "release date", "when will", "is it open"]
        if any(ind in query_lower for ind in realtime_indicators):
            confidence += 0.4
        
        return min(max(confidence, 0.0), 1.0)

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        if self.mcp_client:
            await self.mcp_client.close()
        self._llm = None
        await super().cleanup()
