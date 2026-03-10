"""Base agent class for all agent implementations."""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, AsyncGenerator, Dict, List, Optional, Union

from config.llm import LLMConfig, get_llm
from config.settings import settings

logger = logging.getLogger(__name__)


class AgentStatus(str, Enum):
    """Agent execution status."""
    IDLE = "idle"
    PROCESSING = "processing"
    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"


@dataclass
class AgentContext:
    """Context passed between agents and during execution."""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    conversation_history: List[Dict[str, str]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    parent_agent: Optional[str] = None
    depth: int = 0
    max_depth: int = 5
    
    def add_message(self, role: str, content: str) -> None:
        """Add message to conversation history."""
        self.conversation_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def get_recent_messages(self, n: int = 10) -> List[Dict[str, str]]:
        """Get n most recent messages."""
        return self.conversation_history[-n:]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "user_id": self.user_id,
            "session_id": self.session_id,
            "conversation_history": self.conversation_history,
            "metadata": self.metadata,
            "parent_agent": self.parent_agent,
            "depth": self.depth
        }


@dataclass
class AgentResponse:
    """Standardized agent response."""
    agent_name: str
    query: str
    response: str
    status: AgentStatus
    sources: List[Dict[str, Any]] = field(default_factory=list)
    citations: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    execution_time: float = 0.0
    token_usage: Dict[str, int] = field(default_factory=dict)
    follow_up_questions: List[str] = field(default_factory=list)
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "agent_name": self.agent_name,
            "query": self.query,
            "response": self.response,
            "status": self.status.value,
            "sources": self.sources,
            "citations": self.citations,
            "metadata": self.metadata,
            "execution_time": self.execution_time,
            "token_usage": self.token_usage,
            "follow_up_questions": self.follow_up_questions,
            "error": self.error
        }
    
    @property
    def is_success(self) -> bool:
        """Check if response is successful."""
        return self.status == AgentStatus.SUCCESS


class BaseAgent(ABC):
    """Base class for all AI agents.
    
    Provides common functionality for agent implementations including:
    - Standardized input/output handling
    - Error handling and retries
    - Logging and metrics
    - Context management
    - Streaming support
    """

    def __init__(
        self,
        name: str,
        description: str,
        llm_config: Optional[LLMConfig] = None,
        timeout: float = 60.0,
        max_retries: int = 3,
        retry_delay: float = 1.0
    ):
        """Initialize the base agent.

        Args:
            name: Agent name
            description: Agent description
            llm_config: LLM configuration (uses default if not provided)
            timeout: Processing timeout in seconds
            max_retries: Maximum retry attempts
            retry_delay: Delay between retries
        """
        self.name = name
        self.description = description
        self.llm_config = llm_config or LLMConfig()
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        self._status = AgentStatus.IDLE
        self._initialized = False
        self._logger = logging.getLogger(f"agent.{name}")

    @property
    def status(self) -> AgentStatus:
        """Get current agent status."""
        return self._status

    async def initialize(self) -> None:
        """Initialize agent resources. Override for custom initialization."""
        self._initialized = True
        self._logger.info(f"Agent {self.name} initialized")

    async def process(
        self,
        query: str,
        context: Optional[Union[Dict[str, Any], AgentContext]] = None
    ) -> AgentResponse:
        """Process a query with error handling and retries.

        Args:
            query: Input query string
            context: Optional context

        Returns:
            AgentResponse with results
        """
        start_time = time.time()
        
        # Ensure initialized
        if not self._initialized:
            await self.initialize()
        
        # Convert dict context to AgentContext
        if isinstance(context, dict):
            context = AgentContext(**context)
        elif context is None:
            context = AgentContext()
        
        # Validate input
        if not await self.validate_input(query):
            return AgentResponse(
                agent_name=self.name,
                query=query,
                response="Invalid input query",
                status=AgentStatus.ERROR,
                error="Input validation failed",
                execution_time=time.time() - start_time
            )
        
        # Process with retries
        last_error = None
        for attempt in range(self.max_retries):
            try:
                self._status = AgentStatus.PROCESSING
                
                # Execute with timeout
                response = await asyncio.wait_for(
                    self._process_impl(query, context),
                    timeout=self.timeout
                )
                
                self._status = AgentStatus.SUCCESS
                response.execution_time = time.time() - start_time
                
                self._logger.info(
                    f"Query processed successfully in {response.execution_time:.2f}s"
                )
                
                return response
                
            except asyncio.TimeoutError:
                last_error = "Processing timeout"
                self._status = AgentStatus.TIMEOUT
                self._logger.warning(f"Attempt {attempt + 1} timed out")
                
            except Exception as e:
                last_error = str(e)
                self._status = AgentStatus.ERROR
                self._logger.error(f"Attempt {attempt + 1} failed: {e}")
            
            # Wait before retry
            if attempt < self.max_retries - 1:
                await asyncio.sleep(self.retry_delay * (attempt + 1))
        
        # All retries failed
        return AgentResponse(
            agent_name=self.name,
            query=query,
            response="",
            status=self._status,
            error=last_error,
            execution_time=time.time() - start_time
        )

    @abstractmethod
    async def _process_impl(
        self,
        query: str,
        context: AgentContext
    ) -> AgentResponse:
        """Implementation of query processing. Override in subclasses.

        Args:
            query: Input query string
            context: Agent context

        Returns:
            AgentResponse with results
        """
        pass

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
        # Default implementation - override for true streaming
        response = await self.process(query, context)
        yield response.response

    async def validate_input(self, query: str) -> bool:
        """Validate input query.

        Args:
            query: Input query string

        Returns:
            True if valid, False otherwise
        """
        if not query or not query.strip():
            return False
        
        # Check max length
        if len(query) > 10000:
            self._logger.warning("Query exceeds maximum length")
            return False
        
        return True

    def can_handle(self, query: str, context: Optional[AgentContext] = None) -> float:
        """Determine if agent can handle query and return confidence score.
        
        Args:
            query: Input query
            context: Optional context
            
        Returns:
            Confidence score 0.0-1.0
        """
        # Default implementation - override for specialized routing
        return 0.5

    async def get_tools(self) -> List[Dict[str, Any]]:
        """Get list of tools available to this agent.
        
        Returns:
            List of tool descriptions
        """
        return []

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        self._initialized = False
        self._status = AgentStatus.IDLE
        self._logger.info(f"Agent {self.name} cleaned up")

    def __repr__(self) -> str:
        """String representation."""
        return f"<{self.__class__.__name__}(name='{self.name}', status='{self._status.value}')>"


class ToolAgent(BaseAgent):
    """Base class for agents that use LangChain tools."""
    
    def __init__(
        self,
        name: str,
        description: str,
        tools: Optional[List[Any]] = None,
        **kwargs
    ):
        """Initialize tool agent.
        
        Args:
            name: Agent name
            description: Agent description
            tools: List of LangChain tools
            **kwargs: Additional BaseAgent arguments
        """
        super().__init__(name, description, **kwargs)
        self.tools = tools or []
    
    def add_tool(self, tool: Any) -> None:
        """Add a tool to the agent."""
        self.tools.append(tool)
    
    def remove_tool(self, tool_name: str) -> bool:
        """Remove a tool by name."""
        for i, tool in enumerate(self.tools):
            if getattr(tool, "name", "") == tool_name:
                self.tools.pop(i)
                return True
        return False
    
    async def get_tools(self) -> List[Dict[str, Any]]:
        """Get tool descriptions."""
        return [
            {
                "name": getattr(tool, "name", str(tool)),
                "description": getattr(tool, "description", "")
            }
            for tool in self.tools
        ]


class RAGAgent(BaseAgent):
    """Base class for RAG (Retrieval Augmented Generation) agents."""
    
    def __init__(
        self,
        name: str,
        description: str,
        vector_store: Any = None,
        top_k: int = 5,
        score_threshold: float = 0.5,
        **kwargs
    ):
        """Initialize RAG agent.
        
        Args:
            name: Agent name
            description: Agent description
            vector_store: Vector store service
            top_k: Number of documents to retrieve
            score_threshold: Minimum similarity score
            **kwargs: Additional BaseAgent arguments
        """
        super().__init__(name, description, **kwargs)
        self.vector_store = vector_store
        self.top_k = top_k
        self.score_threshold = score_threshold
    
    async def retrieve_context(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant context for query.
        
        Args:
            query: Search query
            filters: Optional metadata filters
            
        Returns:
            List of relevant documents
        """
        if self.vector_store is None:
            return []
        
        results = await self.vector_store.search(
            query=query,
            limit=self.top_k,
            filters=filters,
            score_threshold=self.score_threshold
        )
        
        return results
    
    def format_context(self, documents: List[Dict[str, Any]]) -> str:
        """Format retrieved documents into context string.
        
        Args:
            documents: List of documents
            
        Returns:
            Formatted context string
        """
        if not documents:
            return ""
        
        context_parts = []
        for i, doc in enumerate(documents, 1):
            text = doc.get("text", "")
            source = doc.get("metadata", {}).get("source", "Unknown")
            context_parts.append(f"[{i}] {text}\n(Source: {source})")
        
        return "\n\n".join(context_parts)
