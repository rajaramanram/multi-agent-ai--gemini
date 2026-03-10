"""AI Agents Module.

This module provides the complete agentic AI system including:
- Base agent classes with common functionality
- Specialized agents for different tasks
- Agent orchestration for multi-agent coordination
"""

from agents.base_agent import (
    AgentContext,
    AgentResponse,
    AgentStatus,
    BaseAgent,
    RAGAgent,
    ToolAgent,
)
from agents.langchain_agent import LangChainAgent
from agents.sql_rag_agent import SQLRAGAgent
from agents.personal_info_agent import PersonalInfoAgent
from agents.web_search_agent import WebSearchAgent
from agents.orchestrator import (
    AgentOrchestrator,
    AgentType,
    ExecutionMode,
    OrchestratorResponse,
    RoutingDecision,
    get_orchestrator,
    shutdown_orchestrator,
)

__all__ = [
    # Base classes
    "BaseAgent",
    "RAGAgent",
    "ToolAgent",
    "AgentContext",
    "AgentResponse",
    "AgentStatus",
    
    # Agent implementations
    "LangChainAgent",
    "SQLRAGAgent",
    "PersonalInfoAgent",
    "WebSearchAgent",
    
    # Orchestration
    "AgentOrchestrator",
    "AgentType",
    "ExecutionMode",
    "OrchestratorResponse",
    "RoutingDecision",
    "get_orchestrator",
    "shutdown_orchestrator",
]
