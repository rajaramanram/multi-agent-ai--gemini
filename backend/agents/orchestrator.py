"""Agent orchestration layer for coordinating multiple agents.

This module provides intelligent routing, sequential/parallel execution,
and result aggregation for the multi-agent system.
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Tuple, Type

from agents.base_agent import (
    AgentContext,
    AgentResponse,
    AgentStatus,
    BaseAgent,
)
from agents.langchain_agent import LangChainAgent
from agents.sql_rag_agent import SQLRAGAgent
from agents.personal_info_agent import PersonalInfoAgent
from agents.web_search_agent import WebSearchAgent
from config.llm import LLMConfig, get_llm
from config.settings import settings
from services.cache_service import CacheService, get_cache_service

logger = logging.getLogger(__name__)


class AgentType(str, Enum):
    """Available agent types."""
    LANGCHAIN = "langchain"
    SQL_RAG = "sql_rag"
    PERSONAL_INFO = "personal_info"
    WEB_SEARCH = "web_search"


class ExecutionMode(str, Enum):
    """Execution modes for multi-agent queries."""
    SINGLE = "single"           # Route to single best agent
    SEQUENTIAL = "sequential"   # Execute agents in sequence
    PARALLEL = "parallel"       # Execute agents in parallel
    CONSENSUS = "consensus"     # Get multiple opinions and synthesize


@dataclass
class RoutingDecision:
    """Result of routing decision."""
    agent_type: AgentType
    confidence: float
    reason: str
    fallback_agents: List[AgentType] = field(default_factory=list)


@dataclass
class OrchestratorResponse:
    """Aggregated response from orchestrator."""
    query: str
    primary_response: AgentResponse
    execution_mode: ExecutionMode
    all_responses: List[AgentResponse] = field(default_factory=list)
    routing_decision: Optional[RoutingDecision] = None
    total_execution_time: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "query": self.query,
            "primary_response": self.primary_response.to_dict(),
            "execution_mode": self.execution_mode.value,
            "all_responses": [r.to_dict() for r in self.all_responses],
            "routing_decision": {
                "agent": self.routing_decision.agent_type.value,
                "confidence": self.routing_decision.confidence,
                "reason": self.routing_decision.reason
            } if self.routing_decision else None,
            "total_execution_time": self.total_execution_time,
            "metadata": self.metadata
        }


class AgentOrchestrator:
    """Orchestrates execution of multiple agents.
    
    Features:
    - Intelligent query routing based on agent capabilities
    - Sequential and parallel execution modes
    - Result aggregation and synthesis
    - Fallback handling
    - Caching of routing decisions
    - Conversation context management
    """

    # Agent type to class mapping
    AGENT_CLASSES: Dict[AgentType, Type[BaseAgent]] = {
        AgentType.LANGCHAIN: LangChainAgent,
        AgentType.SQL_RAG: SQLRAGAgent,
        AgentType.PERSONAL_INFO: PersonalInfoAgent,
        AgentType.WEB_SEARCH: WebSearchAgent,
    }

    def __init__(
        self,
        llm_config: Optional[LLMConfig] = None,
        cache_service: Optional[CacheService] = None,
        enable_routing_cache: bool = True,
        routing_cache_ttl: int = 3600,
        default_timeout: float = 60.0,
        max_parallel_agents: int = 3
    ):
        """Initialize the agent orchestrator.
        
        Args:
            llm_config: LLM configuration for routing
            cache_service: Cache service
            enable_routing_cache: Cache routing decisions
            routing_cache_ttl: Routing cache TTL
            default_timeout: Default agent timeout
            max_parallel_agents: Max agents to run in parallel
        """
        self.llm_config = llm_config or LLMConfig()
        self.cache_service = cache_service
        self.enable_routing_cache = False  # DISABLED: Force fresh routing every time
        self.routing_cache_ttl = routing_cache_ttl
        self.default_timeout = default_timeout
        self.max_parallel_agents = max_parallel_agents
        
        self._agents: Dict[AgentType, BaseAgent] = {}
        self._initialized = False
        self._llm = None
        self._logger = logging.getLogger("orchestrator")

    async def initialize(self) -> None:
        """Initialize orchestrator and agents."""
        if self._initialized:
            return
        
        # Initialize cache service
        if self.cache_service is None and self.enable_routing_cache:
            self.cache_service = get_cache_service()
        
        # Initialize LLM for routing
        self._llm = self.llm_config.get_llm()
        
        # Initialize all agents
        for agent_type, agent_class in self.AGENT_CLASSES.items():
            try:
                agent = agent_class()
                await agent.initialize()
                self._agents[agent_type] = agent
                self._logger.info(f"Initialized agent: {agent_type.value}")
            except Exception as e:
                self._logger.error(f"Failed to initialize {agent_type.value}: {e}")
        
        self._initialized = True
        self._logger.info(f"Orchestrator initialized with {len(self._agents)} agents")

    def get_agent(self, agent_type: AgentType) -> Optional[BaseAgent]:
        """Get agent by type.
        
        Args:
            agent_type: Agent type
            
        Returns:
            Agent instance or None
        """
        return self._agents.get(agent_type)

    async def route_query(
        self,
        query: str,
        context: Optional[AgentContext] = None
    ) -> RoutingDecision:
        """Determine best agent for query.
        
        Args:
            query: User query
            context: Agent context
            
        Returns:
            RoutingDecision with selected agent
        """
        # Check cache
        if self.enable_routing_cache and self.cache_service:
            cache_key = f"routing:{hash(query)}"
            cached = await self.cache_service.get(cache_key)
            if cached:
                # Convert agent_type string back to enum
                cached_copy = cached.copy()
                if isinstance(cached_copy.get('agent_type'), str):
                    cached_copy['agent_type'] = AgentType(cached_copy['agent_type'])
                # Convert fallback agents strings to enums
                if 'fallback_agents' in cached_copy:
                    cached_copy['fallback_agents'] = [
                        AgentType(a) if isinstance(a, str) else a
                        for a in cached_copy['fallback_agents']
                    ]
                return RoutingDecision(**cached_copy)
        
        # Get confidence scores from all agents
        scores: List[Tuple[AgentType, float]] = []
        
        for agent_type, agent in self._agents.items():
            confidence = agent.can_handle(query, context)
            scores.append((agent_type, confidence))
            # Changed to INFO level for debugging
            self._logger.info(f"Agent {agent_type.value}: confidence={confidence:.2f} for query='{query[:50]}'")
        
        # Sort by confidence
        scores.sort(key=lambda x: x[1], reverse=True)
        
        # Select best agent
        best_agent, best_score = scores[0]
        self._logger.info(f"✅ Selected agent: {best_agent.value} with confidence {best_score:.2f}")
        
        # Determine fallbacks
        fallbacks = [
            agent_type for agent_type, score in scores[1:3]
            if score > 0.3
        ]
        
        # Generate reason
        reason = self._generate_routing_reason(query, best_agent, best_score)
        
        decision = RoutingDecision(
            agent_type=best_agent,
            confidence=best_score,
            reason=reason,
            fallback_agents=fallbacks
        )
        
        # Cache decision
        if self.enable_routing_cache and self.cache_service:
            await self.cache_service.set(
                cache_key,
                {
                    "agent_type": decision.agent_type.value,
                    "confidence": decision.confidence,
                    "reason": decision.reason,
                    "fallback_agents": [a.value for a in decision.fallback_agents]
                },
                ttl=self.routing_cache_ttl
            )
        
        return decision

    def _generate_routing_reason(
        self,
        query: str,
        agent_type: AgentType,
        confidence: float
    ) -> str:
        """Generate human-readable routing reason.
        
        Args:
            query: User query
            agent_type: Selected agent
            confidence: Confidence score
            
        Returns:
            Reason string
        """
        reasons = {
            AgentType.LANGCHAIN: "general-purpose query best suited for LangChain agent",
            AgentType.SQL_RAG: "query involves database or structured data analysis",
            AgentType.PERSONAL_INFO: "query relates to user's personal information",
            AgentType.WEB_SEARCH: "query requires real-time web information"
        }
        
        base_reason = reasons.get(agent_type, "best matching agent")
        return f"Routed to {agent_type.value} ({confidence:.0%} confidence): {base_reason}"

    async def execute(
        self,
        query: str,
        context: Optional[AgentContext] = None,
        mode: ExecutionMode = ExecutionMode.SINGLE,
        agent_types: Optional[List[AgentType]] = None,
        attachments: Optional[List[Dict[str, Any]]] = None
    ) -> OrchestratorResponse:
        """Execute query with specified mode.
        
        Args:
            query: User query
            context: Agent context
            mode: Execution mode
            agent_types: Specific agents to use (optional)
            
        Returns:
            OrchestratorResponse
        """
        start_time = time.time()
        
        if not self._initialized:
            await self.initialize()
        
        context = context or AgentContext()

        # If query is empty but attachments exist, synthesize a query
        if not query.strip() and attachments:
            filenames = [a.get("filename", "unknown") for a in attachments]
            query = f"The user has uploaded the following files: {', '.join(filenames)}. Please provide a summary or context about these files if possible."
            logger.info(f"Synthesized query for attachment upload: {query}")
            
        # Add attachments to context metadata
        if attachments:
            context.metadata["attachments"] = attachments
        
        # Execute based on mode
        if mode == ExecutionMode.SINGLE:
            result = await self._execute_single(query, context, agent_types)
        elif mode == ExecutionMode.SEQUENTIAL:
            result = await self._execute_sequential(query, context, agent_types)
        elif mode == ExecutionMode.PARALLEL:
            result = await self._execute_parallel(query, context, agent_types)
        elif mode == ExecutionMode.CONSENSUS:
            result = await self._execute_consensus(query, context, agent_types)
        else:
            raise ValueError(f"Unknown execution mode: {mode}")
        
        result.total_execution_time = time.time() - start_time
        return result

    async def _execute_single(
        self,
        query: str,
        context: AgentContext,
        agent_types: Optional[List[AgentType]] = None
    ) -> OrchestratorResponse:
        """Execute with single best agent.
        
        Args:
            query: User query
            context: Agent context
            agent_types: Specific agents to consider
            
        Returns:
            OrchestratorResponse
        """
        # Route to best agent
        if agent_types and len(agent_types) == 1:
            decision = RoutingDecision(
                agent_type=agent_types[0],
                confidence=1.0,
                reason="Explicitly specified agent"
            )
        else:
            decision = await self.route_query(query, context)
        
        agent = self._agents.get(decision.agent_type)
        
        if not agent:
            # Fallback to LangChain
            agent = self._agents.get(AgentType.LANGCHAIN)
            if not agent:
                return OrchestratorResponse(
                    query=query,
                    primary_response=AgentResponse(
                        agent_name="orchestrator",
                        query=query,
                        response="No agents available to handle this query.",
                        status=AgentStatus.ERROR,
                        error="No agents initialized"
                    ),
                    execution_mode=ExecutionMode.SINGLE,
                    routing_decision=decision
                )
        
        # Execute agent
        response = await agent.process(query, context)
        
        # Try fallback if failed
        if not response.is_success and decision.fallback_agents:
            for fallback_type in decision.fallback_agents:
                fallback_agent = self._agents.get(fallback_type)
                if fallback_agent:
                    self._logger.info(f"Trying fallback: {fallback_type.value}")
                    response = await fallback_agent.process(query, context)
                    if response.is_success:
                        break
        
        return OrchestratorResponse(
            query=query,
            primary_response=response,
            execution_mode=ExecutionMode.SINGLE,
            all_responses=[response],
            routing_decision=decision
        )

    async def _execute_sequential(
        self,
        query: str,
        context: AgentContext,
        agent_types: Optional[List[AgentType]] = None
    ) -> OrchestratorResponse:
        """Execute agents sequentially, passing context between them.
        
        Args:
            query: User query
            context: Agent context
            agent_types: Agents to execute
            
        Returns:
            OrchestratorResponse
        """
        agent_types = agent_types or list(self._agents.keys())
        responses: List[AgentResponse] = []
        current_context = context
        
        for agent_type in agent_types:
            agent = self._agents.get(agent_type)
            if not agent:
                continue
            
            # Execute agent
            response = await agent.process(query, current_context)
            responses.append(response)
            
            # Update context with response
            if response.is_success:
                current_context.metadata[f"{agent_type.value}_response"] = response.response
                current_context.add_message("assistant", response.response)
        
        # Use last successful response as primary
        primary = next(
            (r for r in reversed(responses) if r.is_success),
            responses[-1] if responses else AgentResponse(
                agent_name="orchestrator",
                query=query,
                response="No agents produced a response.",
                status=AgentStatus.ERROR
            )
        )
        
        return OrchestratorResponse(
            query=query,
            primary_response=primary,
            execution_mode=ExecutionMode.SEQUENTIAL,
            all_responses=responses,
            metadata={"agents_executed": len(responses)}
        )

    async def _execute_parallel(
        self,
        query: str,
        context: AgentContext,
        agent_types: Optional[List[AgentType]] = None
    ) -> OrchestratorResponse:
        """Execute multiple agents in parallel.
        
        Args:
            query: User query
            context: Agent context
            agent_types: Agents to execute
            
        Returns:
            OrchestratorResponse
        """
        agent_types = agent_types or list(self._agents.keys())
        agent_types = agent_types[:self.max_parallel_agents]
        
        # Create tasks for each agent
        tasks = []
        for agent_type in agent_types:
            agent = self._agents.get(agent_type)
            if agent:
                tasks.append(self._execute_with_timeout(agent, query, context))
        
        # Execute in parallel
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter successful responses
        valid_responses: List[AgentResponse] = []
        for response in responses:
            if isinstance(response, AgentResponse):
                valid_responses.append(response)
            elif isinstance(response, Exception):
                self._logger.error(f"Agent failed: {response}")
        
        # Select best response
        if valid_responses:
            # Prefer successful responses with higher confidence
            primary = max(
                valid_responses,
                key=lambda r: (r.is_success, len(r.response))
            )
        else:
            primary = AgentResponse(
                agent_name="orchestrator",
                query=query,
                response="All agents failed to produce a response.",
                status=AgentStatus.ERROR
            )
        
        return OrchestratorResponse(
            query=query,
            primary_response=primary,
            execution_mode=ExecutionMode.PARALLEL,
            all_responses=valid_responses,
            metadata={
                "agents_executed": len(tasks),
                "successful_responses": len([r for r in valid_responses if r.is_success])
            }
        )

    async def _execute_consensus(
        self,
        query: str,
        context: AgentContext,
        agent_types: Optional[List[AgentType]] = None
    ) -> OrchestratorResponse:
        """Execute agents and synthesize a consensus response.
        
        Args:
            query: User query
            context: Agent context
            agent_types: Agents to consult
            
        Returns:
            OrchestratorResponse
        """
        # First get parallel responses
        parallel_result = await self._execute_parallel(query, context, agent_types)
        
        if len(parallel_result.all_responses) < 2:
            return parallel_result
        
        # Synthesize responses
        successful_responses = [
            r for r in parallel_result.all_responses if r.is_success
        ]
        
        if not successful_responses:
            return parallel_result
        
        # Create synthesis prompt
        synthesis = await self._synthesize_responses(query, successful_responses)
        
        synthesized_response = AgentResponse(
            agent_name="orchestrator",
            query=query,
            response=synthesis,
            status=AgentStatus.SUCCESS,
            sources=[
                {"agent": r.agent_name, "excerpt": r.response[:200]}
                for r in successful_responses
            ],
            metadata={
                "synthesized_from": [r.agent_name for r in successful_responses]
            }
        )
        
        return OrchestratorResponse(
            query=query,
            primary_response=synthesized_response,
            execution_mode=ExecutionMode.CONSENSUS,
            all_responses=parallel_result.all_responses,
            metadata={
                "agents_consulted": len(successful_responses)
            }
        )

    async def _synthesize_responses(
        self,
        query: str,
        responses: List[AgentResponse]
    ) -> str:
        """Synthesize multiple agent responses.
        
        Args:
            query: Original query
            responses: Agent responses
            
        Returns:
            Synthesized response
        """
        from langchain_core.messages import HumanMessage, SystemMessage
        
        response_text = "\n\n".join([
            f"**{r.agent_name}:**\n{r.response}"
            for r in responses
        ])
        
        prompt = f"""You are synthesizing responses from multiple AI agents.
        
Question: {query}

Agent Responses:
{response_text}

Please synthesize these responses into a single, comprehensive answer that:
1. Combines the best information from each source
2. Resolves any contradictions by preferring more specific information
3. Maintains proper citations where applicable
4. Is well-organized and easy to read"""
        
        messages = [
            SystemMessage(content="You are an expert at synthesizing information from multiple sources."),
            HumanMessage(content=prompt)
        ]
        
        result = await self._llm.ainvoke(messages)
        return result.content

    async def _execute_with_timeout(
        self,
        agent: BaseAgent,
        query: str,
        context: AgentContext
    ) -> AgentResponse:
        """Execute agent with timeout.
        
        Args:
            agent: Agent to execute
            query: User query
            context: Agent context
            
        Returns:
            AgentResponse
        """
        try:
            return await asyncio.wait_for(
                agent.process(query, context),
                timeout=self.default_timeout
            )
        except asyncio.TimeoutError:
            return AgentResponse(
                agent_name=agent.name,
                query=query,
                response="",
                status=AgentStatus.TIMEOUT,
                error="Agent execution timed out"
            )

    async def process_stream(
        self,
        query: str,
        context: Optional[AgentContext] = None,
        agent_type: Optional[AgentType] = None,
        attachments: Optional[List[Dict[str, Any]]] = None
    ) -> AsyncGenerator[str, None]:
        """Process query with streaming response.
        
        Args:
            query: User query
            context: Agent context
            agent_type: Specific agent to use
            attachments: Optional file metadata
            
        Yields:
            Response chunks
        """
        if not self._initialized:
            await self.initialize()
        
        context = context or AgentContext()

        # If query is empty but attachments exist, synthesize a query
        if not query.strip() and attachments:
            filenames = [a.get("filename", "unknown") for a in attachments]
            query = f"The user has uploaded the following files: {', '.join(filenames)}. Please provide a summary or context about these files if possible."
            logger.info(f"Synthesized query for attachment upload: {query}")
            
        # Add attachments to context metadata
        if attachments:
            context.metadata["attachments"] = attachments
        
        # Route if not specified
        if agent_type is None:
            decision = await self.route_query(query, context)
            agent_type = decision.agent_type
            # Safely get the value whether it's an enum or string
            agent_type_str = agent_type.value if isinstance(agent_type, AgentType) else str(agent_type)
            yield f"🤖 Routing to {agent_type_str}...\n\n"
        
        # Ensure agent_type is an AgentType enum
        if isinstance(agent_type, str):
            try:
                agent_type = AgentType(agent_type)
            except ValueError:
                yield f"Error: Unknown agent type '{agent_type}'."
                return
        
        agent = self._agents.get(agent_type)
        if not agent:
            yield "Error: No suitable agent found."
            return
        
        # Stream from agent
        async for chunk in agent.process_stream(query, context):
            yield chunk

    async def cleanup_all(self) -> None:
        """Clean up all agent resources."""
        for agent_type, agent in self._agents.items():
            try:
                await agent.cleanup()
            except Exception as e:
                self._logger.error(f"Failed to cleanup {agent_type.value}: {e}")
        
        self._agents.clear()
        self._initialized = False
        self._logger.info("Orchestrator cleaned up")

    def get_available_agents(self) -> List[Dict[str, Any]]:
        """Get list of available agents.
        
        Returns:
            List of agent info dicts
        """
        return [
            {
                "type": agent_type.value,
                "name": agent.name,
                "description": agent.description,
                "status": agent.status.value
            }
            for agent_type, agent in self._agents.items()
        ]


# Singleton instance
_orchestrator: Optional[AgentOrchestrator] = None


def get_orchestrator() -> AgentOrchestrator:
    """Get orchestrator singleton.
    
    Returns:
        AgentOrchestrator instance
    """
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator


async def shutdown_orchestrator() -> None:
    """Shutdown orchestrator."""
    global _orchestrator
    if _orchestrator:
        await _orchestrator.cleanup_all()
        _orchestrator = None
