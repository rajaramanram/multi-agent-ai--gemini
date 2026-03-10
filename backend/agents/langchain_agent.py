"""LangChain agent implementation (Tool 1).

This is the primary general-purpose agent using LangChain's ReAct pattern
with support for multiple tools and streaming responses.
"""

import logging
from typing import Any, AsyncGenerator, Dict, List, Optional

# Fixed import for newer langchain versions
from langchain.agents import create_react_agent
from langchain.agents.agent import AgentExecutor
from langchain.tools import Tool, StructuredTool
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage

from agents.base_agent import (
    AgentContext,
    AgentResponse,
    AgentStatus,
    ToolAgent,
)
from config.llm import LLMConfig, get_llm
from config.settings import settings
from services.cache_service import CacheService, get_cache_service
from services.embedding_service import EmbeddingService, get_embedding_service
from services.vector_store import VectorStoreService, get_vector_store_service

logger = logging.getLogger(__name__)


# ReAct prompt template
REACT_PROMPT = """You are a helpful AI assistant with access to various tools.
Answer the following questions as best you can using the available tools.

You have access to the following tools:
{tools}

IMPORTANT GUIDELINES:
- When users ask about uploaded documents or files, ALWAYS use the KnowledgeBase tool to search for relevant information
- The KnowledgeBase contains indexed content from uploaded PDF, DOCX, and TXT files
- If a user mentions a specific file name or asks "what is in the document", use KnowledgeBase to retrieve the content

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!

Question: {input}
Thought: {agent_scratchpad}"""


class LangChainAgent(ToolAgent):
    """LangChain-based general purpose agent.

    This is Tool 1: Python LangChain Agent for general-purpose tasks.
    Uses the ReAct pattern for reasoning and action selection.
    
    Features:
    - Multiple tool support (calculator, knowledge base, web search, etc.)
    - Conversation memory
    - Streaming responses
    - Caching for repeated queries
    """

    def __init__(
        self,
        llm_config: Optional[LLMConfig] = None,
        vector_store: Optional[VectorStoreService] = None,
        cache_service: Optional[CacheService] = None,
        enable_cache: bool = True,
        cache_ttl: int = 3600,
        collection_name: str = "knowledge_base",
        **kwargs
    ):
        """Initialize the LangChain agent.
        
        Args:
            llm_config: LLM configuration
            vector_store: Vector store service for RAG
            cache_service: Cache service
            enable_cache: Whether to cache responses
            cache_ttl: Cache TTL in seconds
            collection_name: Vector collection for knowledge base
            **kwargs: Additional BaseAgent arguments
        """
        super().__init__(
            name="LangChain Agent",
            description="General-purpose AI agent using LangChain with ReAct pattern",
            **kwargs
        )
        
        self.llm_config = llm_config or LLMConfig()
        self.vector_store = vector_store
        self.cache_service = cache_service
        self.enable_cache = enable_cache
        self.cache_ttl = cache_ttl
        self.collection_name = collection_name
        
        self._agent_executor: Optional[AgentExecutor] = None
        self._llm = None

    async def initialize(self) -> None:
        """Initialize agent with LLM and tools."""
        await super().initialize()
        
        
        # Initialize services if not provided
        if self.vector_store is None:
            self.vector_store = get_vector_store_service()
        
        # TEMPORARILY DISABLED FOR DEBUGGING
        # if self.cache_service is None and self.enable_cache:
        #     self.cache_service = get_cache_service()
        self.enable_cache = False  # Force disable cache for debugging
        logger.warning("⚠️ CACHE DISABLED FOR DEBUGGING")
        
        # Initialize LLM
        self._llm = self.llm_config.get_llm()
        
        # Create default tools
        self.tools = self._create_default_tools()
        
        # Create agent
        self._agent_executor = self._create_agent()
        
        self._logger.info(f"LangChain agent initialized with {len(self.tools)} tools")

    def _create_default_tools(self) -> List[Tool]:
        """Create default tools for the agent.
        
        Returns:
            List of LangChain tools
        """
        tools = [
            Tool(
                name="Calculator",
                func=self._calculator_sync,
                coroutine=self._calculator,
                description="Useful for mathematical calculations. Input should be a mathematical expression."
            ),
            Tool(
                name="KnowledgeBase",
                func=lambda q: "Use async version",
                coroutine=self._knowledge_base_search,
                description="Search the knowledge base for information from uploaded documents (PDF, DOCX, TXT files). Use this tool when the user asks about document content, uploaded files, or stored information. Input should be a search query about the document content."
            ),
            Tool(
                name="CurrentInfo",
                func=lambda q: "Use async version", 
                coroutine=self._get_current_info,
                description="Get current information like date, time, or system status."
            ),
        ]
        
        return tools

    def _calculator_sync(self, expression: str) -> str:
        """Synchronous calculator wrapper."""
        import asyncio
        return asyncio.run(self._calculator(expression))

    async def _calculator(self, expression: str) -> str:
        """Safe mathematical calculator.
        
        Args:
            expression: Mathematical expression
            
        Returns:
            Calculation result
        """
        try:
            # Only allow safe mathematical operations
            allowed_chars = set("0123456789+-*/.() ")
            if not all(c in allowed_chars for c in expression):
                return "Error: Invalid characters in expression. Only numbers and basic operators allowed."
            
            # Evaluate safely
            result = eval(expression, {"__builtins__": {}}, {})
            return f"Result: {result}"
        except ZeroDivisionError:
            return "Error: Division by zero"
        except Exception as e:
            return f"Error: Could not calculate - {str(e)}"

    async def _knowledge_base_search(self, query: str) -> str:
        """Search knowledge base using vector store.
        
        Args:
            query: Search query
            
        Returns:
            Search results formatted as string
        """
        if self.vector_store is None:
            return "Knowledge base is not available."
        
        try:
            logger.info(f"Searching knowledge base for: '{query}' in collection '{self.collection_name}'")
            results = await self.vector_store.search(
                query=query,
                collection_name=self.collection_name,
                limit=5
            )
            logger.info(f"Vector store returned {len(results)} results")
            for i, res in enumerate(results):
                logger.debug(f"Result {i}: score={res.get('score')}, text={res.get('text', '')[:100]}...")
            
            if not results:
                return "No relevant information found in the knowledge base."
            
            # Format results
            formatted = []
            for i, result in enumerate(results, 1):
                text = result.get("text", "")[:500]  # Truncate long texts
                score = result.get("score", 0)
                source = result.get("metadata", {}).get("source", "Unknown")
                formatted.append(f"[{i}] (Relevance: {score:.2f})\n{text}\nSource: {source}")
            
            return "\n\n".join(formatted)
            
        except Exception as e:
            self._logger.error(f"Knowledge base search error: {e}")
            return f"Error searching knowledge base: {str(e)}"

    async def _get_current_info(self, query: str) -> str:
        """Get current system information.
        
        Args:
            query: Type of information requested
            
        Returns:
            Current information
        """
        from datetime import datetime
        
        query_lower = query.lower()
        
        if "date" in query_lower:
            return f"Current date: {datetime.now().strftime('%Y-%m-%d')}"
        elif "time" in query_lower:
            return f"Current time: {datetime.now().strftime('%H:%M:%S')}"
        elif "datetime" in query_lower or "now" in query_lower:
            return f"Current date and time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        else:
            return f"System status: Online. Current time: {datetime.now().isoformat()}"

    def _create_agent(self) -> AgentExecutor:
        """Create the ReAct agent executor.
        
        Returns:
            AgentExecutor instance
        """
        prompt = PromptTemplate.from_template(REACT_PROMPT)
        
        agent = create_react_agent(
            llm=self._llm,
            tools=self.tools,
            prompt=prompt
        )
        
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=settings.debug,
            handle_parsing_errors=True,
            max_iterations=10,
            return_intermediate_steps=True
        )

    async def _process_impl(
        self,
        query: str,
        context: AgentContext
    ) -> AgentResponse:
        """Process query using LangChain agent.

        Args:
            query: Input query string
            context: Agent context

        Returns:
            AgentResponse with results
        """
        # Check cache first
        cache_key = f"langchain:{hash(query)}"
        if self.enable_cache and self.cache_service:
            cached = await self.cache_service.get(cache_key)
            if cached:
                self._logger.info("Returning cached response")
                return AgentResponse(
                    agent_name=self.name,
                    query=query,
                    response=cached["response"],
                    status=AgentStatus.SUCCESS,
                    sources=cached.get("sources", []),
                    metadata={"cached": True}
                )
        
        # Ensure agent is initialized
        if self._agent_executor is None:
            await self.initialize()
        
        try:
            # Execute agent
            result = await self._agent_executor.ainvoke({
                "input": query,
                "chat_history": self._format_chat_history(context)
            })
            
            response_text = result.get("output", "")
            intermediate_steps = result.get("intermediate_steps", [])
            
            # Extract sources from tool usage
            sources = self._extract_sources(intermediate_steps)
            
            # Build response
            response = AgentResponse(
                agent_name=self.name,
                query=query,
                response=response_text,
                status=AgentStatus.SUCCESS,
                sources=sources,
                metadata={
                    "intermediate_steps": len(intermediate_steps),
                    "tools_used": [step[0].tool for step in intermediate_steps if step]
                }
            )
            
            # Cache successful response
            if self.enable_cache and self.cache_service:
                await self.cache_service.set(
                    cache_key,
                    {"response": response_text, "sources": sources},
                    ttl=self.cache_ttl
                )
            
            return response
            
        except Exception as e:
            self._logger.error(f"Agent execution error: {e}")
            return AgentResponse(
                agent_name=self.name,
                query=query,
                response=f"I encountered an error while processing your request: {str(e)}",
                status=AgentStatus.ERROR,
                error=str(e)
            )

    def _format_chat_history(self, context: AgentContext) -> List[Any]:
        """Format conversation history for agent.
        
        Args:
            context: Agent context
            
        Returns:
            Formatted chat history
        """
        history = []
        for msg in context.get_recent_messages(10):
            if msg["role"] == "user":
                history.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                history.append(AIMessage(content=msg["content"]))
        return history

    def _extract_sources(self, intermediate_steps: List) -> List[Dict[str, Any]]:
        """Extract sources from intermediate steps.
        
        Args:
            intermediate_steps: Agent intermediate steps
            
        Returns:
            List of source citations
        """
        sources = []
        for step in intermediate_steps:
            if len(step) >= 2:
                action, observation = step[0], step[1]
                if action.tool == "KnowledgeBase" and observation:
                    sources.append({
                        "tool": action.tool,
                        "query": action.tool_input,
                        "result_snippet": str(observation)[:200]
                    })
        return sources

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
        
        if self._agent_executor is None:
            await self.initialize()
        
        try:
            async for event in self._agent_executor.astream_events(
                {"input": query, "chat_history": self._format_chat_history(context)},
                version="v1"
            ):
                kind = event["event"]
                if kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    # Safely handle both BaseMessageChunk objects and plain strings
                    content = getattr(chunk, "content", chunk) if chunk else ""
                    if content:
                        yield content
                        
        except Exception as e:
            self._logger.error(f"Streaming error: {e}")
            yield f"Error: {str(e)}"

    def can_handle(self, query: str, context: Optional[AgentContext] = None) -> float:
        """Determine confidence for handling query.
        
        Args:
            query: Input query
            context: Optional context
            
        Returns:
            Confidence score 0.0-1.0
        """
        # LangChain agent is general purpose, so it has moderate base confidence
        confidence = 0.6
        
        query_lower = query.lower()
        
        # Higher confidence for general questions
        general_indicators = ["what", "how", "why", "explain", "help", "tell me"]
        if any(ind in query_lower for ind in general_indicators):
            confidence += 0.2
        
        # Higher for calculation requests
        if any(word in query_lower for word in ["calculate", "compute", "math", "sum"]):
            confidence += 0.15
        
        # Slightly lower for very specific domain queries
        specific_indicators = ["my data", "my files", "database query", "sql"]
        if any(ind in query_lower for ind in specific_indicators):
            confidence -= 0.2
        
        return min(max(confidence, 0.0), 1.0)

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        self._agent_executor = None
        self._llm = None
        await super().cleanup()
