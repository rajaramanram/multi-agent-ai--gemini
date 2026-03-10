# Agent Task Template Guide

## Overview

This document provides templates and guidelines for creating, configuring, and executing agent tasks in the Technology Agentic RAG system.

---

## Table of Contents

1. [Agent Context Template](#agent-context-template)
2. [Agent Response Template](#agent-response-template)
3. [Task Configuration Templates](#task-configuration-templates)
4. [Prompt Templates](#prompt-templates)
5. [Tool Definitions](#tool-definitions)
6. [Error Handling Templates](#error-handling-templates)
7. [Testing Templates](#testing-templates)

---

## Agent Context Template

### AgentContext Structure

```python
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime

@dataclass
class AgentContext:
    """Context passed to agents for task execution."""
    
    # Required fields
    user_id: str                          # Unique user identifier
    query: str                            # User's query/request
    
    # Optional context
    conversation_id: Optional[str] = None  # For multi-turn conversations
    session_id: Optional[str] = None       # Current session identifier
    
    # Conversation history
    history: List[Dict[str, str]] = field(default_factory=list)
    # Format: [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
    
    # Additional context
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Can include: user_preferences, permissions, timezone, language, etc.
    
    # Timestamp
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    # Execution hints
    max_tokens: int = 2000
    temperature: float = 0.7
    timeout_seconds: int = 30
```

### Context Creation Examples

#### Basic Context

```python
context = AgentContext(
    user_id="user_123",
    query="What are the latest Python features?"
)
```

#### Full Context with History

```python
context = AgentContext(
    user_id="user_123",
    query="Can you explain more about pattern matching?",
    conversation_id="conv_456",
    session_id="session_789",
    history=[
        {"role": "user", "content": "What are the latest Python features?"},
        {"role": "assistant", "content": "Python 3.10+ introduced pattern matching..."}
    ],
    metadata={
        "user_role": "developer",
        "expertise_level": "intermediate",
        "preferred_language": "en",
        "timezone": "UTC"
    },
    max_tokens=3000,
    temperature=0.5
)
```

---

## Agent Response Template

### AgentResponse Structure

```python
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class ResponseStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    ERROR = "error"
    TIMEOUT = "timeout"

@dataclass
class AgentResponse:
    """Standardized agent response format."""
    
    # Core response
    agent_name: str                        # Name of the responding agent
    response: str                          # Main response text
    
    # Quality indicators
    confidence: float = 0.0                # 0.0 to 1.0 confidence score
    status: ResponseStatus = ResponseStatus.SUCCESS
    
    # Sources and citations
    sources: List[Dict[str, Any]] = field(default_factory=list)
    # Format: [{"id": "...", "title": "...", "url": "...", "snippet": "..."}]
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Can include: tokens_used, model_name, processing_time, etc.
    
    # Error information (if applicable)
    error: Optional[str] = None
    
    # Suggested follow-ups
    follow_ups: List[str] = field(default_factory=list)
```

### Response Examples

#### Successful Response

```python
response = AgentResponse(
    agent_name="langchain_agent",
    response="Python 3.10 introduced structural pattern matching with the match/case syntax...",
    confidence=0.92,
    status=ResponseStatus.SUCCESS,
    sources=[
        {
            "id": "src_1",
            "title": "Python 3.10 Release Notes",
            "url": "https://docs.python.org/3/whatsnew/3.10.html",
            "snippet": "Structural Pattern Matching..."
        }
    ],
    metadata={
        "tokens_used": 450,
        "model": "gemini-1.5-pro",
        "processing_time_ms": 1200
    },
    follow_ups=[
        "Can you show an example of pattern matching?",
        "How does Python pattern matching compare to Rust?",
        "What are common use cases for pattern matching?"
    ]
)
```

#### Partial Response (with fallback)

```python
response = AgentResponse(
    agent_name="sql_rag_agent",
    response="I found partial information about your query...",
    confidence=0.65,
    status=ResponseStatus.PARTIAL,
    metadata={
        "note": "Some tables were not accessible",
        "tables_queried": ["users", "orders"],
        "tables_failed": ["analytics"]
    }
)
```

#### Error Response

```python
response = AgentResponse(
    agent_name="web_search_agent",
    response="",
    confidence=0.0,
    status=ResponseStatus.ERROR,
    error="External search service unavailable. Please try again later.",
    metadata={
        "error_code": "SERVICE_UNAVAILABLE",
        "retry_after_seconds": 60
    }
)
```

---

## Task Configuration Templates

### Single Agent Task

```python
task_config = {
    "task_id": "task_001",
    "name": "Simple Query",
    "description": "Handle a simple informational query",
    
    "execution": {
        "mode": "SINGLE",
        "primary_agent": "langchain_agent",
        "fallback_agents": ["web_search_agent"],
        "timeout_seconds": 30
    },
    
    "retry": {
        "max_attempts": 3,
        "backoff_multiplier": 2,
        "initial_delay_ms": 1000
    },
    
    "caching": {
        "enabled": True,
        "ttl_seconds": 300,
        "cache_key_prefix": "simple_query"
    }
}
```

### Parallel Agent Task

```python
task_config = {
    "task_id": "task_002",
    "name": "Research Query",
    "description": "Gather information from multiple sources",
    
    "execution": {
        "mode": "PARALLEL",
        "agents": [
            "langchain_agent",
            "web_search_agent",
            "sql_rag_agent"
        ],
        "timeout_seconds": 45,
        "fail_fast": False  # Continue even if one agent fails
    },
    
    "aggregation": {
        "strategy": "merge",  # merge, best_score, weighted
        "weights": {
            "langchain_agent": 0.4,
            "web_search_agent": 0.35,
            "sql_rag_agent": 0.25
        }
    },
    
    "post_processing": {
        "deduplicate_sources": True,
        "generate_summary": True,
        "max_sources": 10
    }
}
```

### Sequential Agent Task

```python
task_config = {
    "task_id": "task_003",
    "name": "Multi-Step Analysis",
    "description": "Perform step-by-step analysis with context passing",
    
    "execution": {
        "mode": "SEQUENTIAL",
        "pipeline": [
            {
                "step": 1,
                "agent": "sql_rag_agent",
                "purpose": "Fetch raw data",
                "output_key": "raw_data"
            },
            {
                "step": 2,
                "agent": "langchain_agent",
                "purpose": "Analyze data",
                "input_from": ["raw_data"],
                "output_key": "analysis"
            },
            {
                "step": 3,
                "agent": "langchain_agent",
                "purpose": "Generate recommendations",
                "input_from": ["raw_data", "analysis"],
                "output_key": "recommendations"
            }
        ],
        "timeout_seconds": 90
    },
    
    "context_passing": {
        "strategy": "accumulate",  # accumulate, latest_only, selective
        "max_context_tokens": 4000
    }
}
```

### Consensus Agent Task

```python
task_config = {
    "task_id": "task_004",
    "name": "Verified Answer",
    "description": "Get consensus from multiple agents for accuracy",
    
    "execution": {
        "mode": "CONSENSUS",
        "agents": [
            "langchain_agent",
            "web_search_agent",
            "sql_rag_agent"
        ],
        "timeout_seconds": 60
    },
    
    "consensus": {
        "min_agreement": 0.6,  # 60% agreement required
        "voting_strategy": "weighted",  # simple, weighted, confidence_based
        "weights": {
            "langchain_agent": 1.0,
            "web_search_agent": 1.2,
            "sql_rag_agent": 0.8
        },
        "tiebreaker": "highest_confidence"
    },
    
    "conflict_resolution": {
        "strategy": "synthesize",  # synthesize, prefer_highest_confidence, escalate
        "include_dissenting_views": True
    }
}
```

---

## Prompt Templates

### System Prompt Template

```python
SYSTEM_PROMPT_TEMPLATE = """You are {agent_name}, a specialized AI assistant for {domain}.

Your capabilities:
{capabilities}

Guidelines:
1. Always provide accurate, well-sourced information
2. Cite sources when available using [1], [2] format
3. If uncertain, express your confidence level
4. Stay within your area of expertise
5. Ask for clarification if the query is ambiguous

Current context:
- User: {user_id}
- Session: {session_id}
- Time: {timestamp}

{additional_instructions}
"""
```

### Query Analysis Prompt

```python
QUERY_ANALYSIS_PROMPT = """Analyze the following user query and extract:

1. Primary Intent: What is the user trying to accomplish?
2. Domain: What subject area does this relate to?
3. Complexity: Simple, Medium, or Complex
4. Required Information: What data/knowledge is needed?
5. Suggested Agents: Which agents should handle this?

Query: {query}

Previous Context:
{history}

Provide your analysis in JSON format:
{{
    "intent": "...",
    "domain": "...",
    "complexity": "...",
    "required_info": ["...", "..."],
    "suggested_agents": ["...", "..."],
    "confidence": 0.0-1.0
}}
"""
```

### RAG Prompt Template

```python
RAG_PROMPT_TEMPLATE = """Use the following retrieved context to answer the user's question.
If the context doesn't contain relevant information, say so clearly.

Context:
{context}

Question: {query}

Instructions:
- Base your answer on the provided context
- Cite specific sources using [1], [2] notation
- If information is incomplete, acknowledge limitations
- Provide a confidence level for your answer

Answer:"""
```

### SQL Generation Prompt

```python
SQL_GENERATION_PROMPT = """Generate a SQL query to answer the user's question.

Database Schema:
{schema}

User Question: {query}

Requirements:
1. Use only tables and columns that exist in the schema
2. Limit results to {max_rows} rows unless specified otherwise
3. Use appropriate JOINs for related data
4. Include meaningful column aliases
5. Handle NULL values appropriately

Previous queries in this session:
{query_history}

Return the SQL query wrapped in ```sql``` markers.
Also explain what the query does.
"""
```

### Synthesis Prompt (for multi-agent responses)

```python
SYNTHESIS_PROMPT = """Synthesize the following responses from multiple agents into a coherent answer.

Agent Responses:
{agent_responses}

Requirements:
1. Combine complementary information
2. Resolve any contradictions by noting confidence levels
3. Maintain proper citations from each source
4. Highlight any gaps or uncertainties
5. Create a unified, well-structured response

Synthesized Response:"""
```

---

## Tool Definitions

### Calculator Tool

```python
CALCULATOR_TOOL = {
    "name": "calculator",
    "description": "Perform mathematical calculations. Supports basic arithmetic, percentages, and common functions.",
    "parameters": {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "Mathematical expression to evaluate (e.g., '2 + 2', '15% of 200')"
            }
        },
        "required": ["expression"]
    },
    "examples": [
        {"input": "2 + 2", "output": "4"},
        {"input": "15% of 200", "output": "30"},
        {"input": "sqrt(16)", "output": "4"}
    ]
}
```

### Knowledge Base Search Tool

```python
KNOWLEDGE_BASE_TOOL = {
    "name": "knowledge_base_search",
    "description": "Search the internal knowledge base for relevant documents and information.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query"
            },
            "filters": {
                "type": "object",
                "description": "Optional filters (category, date_range, etc.)"
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results",
                "default": 5
            }
        },
        "required": ["query"]
    }
}
```

### Web Search Tool

```python
WEB_SEARCH_TOOL = {
    "name": "web_search",
    "description": "Search the web for current information. Best for recent events, news, and real-time data.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query"
            },
            "num_results": {
                "type": "integer",
                "description": "Number of results to return",
                "default": 5,
                "maximum": 10
            },
            "time_range": {
                "type": "string",
                "enum": ["day", "week", "month", "year", "all"],
                "description": "Time range for results"
            }
        },
        "required": ["query"]
    }
}
```

### Database Query Tool

```python
DATABASE_QUERY_TOOL = {
    "name": "database_query",
    "description": "Execute read-only SQL queries against the database.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "SQL query to execute (SELECT only)"
            },
            "database": {
                "type": "string",
                "description": "Target database name",
                "enum": ["main", "analytics", "logs"]
            },
            "timeout": {
                "type": "integer",
                "description": "Query timeout in seconds",
                "default": 30
            }
        },
        "required": ["query"]
    },
    "security": {
        "allowed_operations": ["SELECT"],
        "max_rows": 1000,
        "require_limit": True
    }
}
```

---

## Error Handling Templates

### Error Response Template

```python
ERROR_TEMPLATES = {
    "TIMEOUT": {
        "message": "The request took too long to process. Please try again or simplify your query.",
        "user_action": "Try breaking your question into smaller parts",
        "retry_allowed": True,
        "retry_delay_seconds": 5
    },
    
    "RATE_LIMITED": {
        "message": "You've made too many requests. Please wait before trying again.",
        "user_action": "Wait {retry_after} seconds before retrying",
        "retry_allowed": True,
        "retry_delay_seconds": 60
    },
    
    "SERVICE_UNAVAILABLE": {
        "message": "The service is temporarily unavailable. Our team has been notified.",
        "user_action": "Please try again in a few minutes",
        "retry_allowed": True,
        "retry_delay_seconds": 120
    },
    
    "INVALID_QUERY": {
        "message": "I couldn't understand your query. Could you please rephrase it?",
        "user_action": "Try rephrasing your question with more specific details",
        "retry_allowed": True,
        "retry_delay_seconds": 0
    },
    
    "NO_RESULTS": {
        "message": "I couldn't find relevant information for your query.",
        "user_action": "Try using different keywords or check your spelling",
        "retry_allowed": True,
        "retry_delay_seconds": 0
    },
    
    "PERMISSION_DENIED": {
        "message": "You don't have permission to access this information.",
        "user_action": "Contact your administrator for access",
        "retry_allowed": False,
        "retry_delay_seconds": None
    }
}
```

### Retry Configuration

```python
RETRY_CONFIG = {
    "default": {
        "max_attempts": 3,
        "initial_delay_ms": 1000,
        "max_delay_ms": 10000,
        "backoff_multiplier": 2,
        "retryable_exceptions": [
            "TimeoutError",
            "ConnectionError",
            "ServiceUnavailableError"
        ]
    },
    
    "aggressive": {
        "max_attempts": 5,
        "initial_delay_ms": 500,
        "max_delay_ms": 5000,
        "backoff_multiplier": 1.5
    },
    
    "conservative": {
        "max_attempts": 2,
        "initial_delay_ms": 2000,
        "max_delay_ms": 20000,
        "backoff_multiplier": 3
    }
}
```

---

## Testing Templates

### Unit Test Template

```python
import pytest
from agents.langchain_agent import LangChainAgent
from agents.base_agent import AgentContext, AgentResponse

class TestLangChainAgent:
    """Unit tests for LangChain Agent."""
    
    @pytest.fixture
    def agent(self):
        """Create agent instance for testing."""
        return LangChainAgent(name="test_agent")
    
    @pytest.fixture
    def context(self):
        """Create test context."""
        return AgentContext(
            user_id="test_user",
            query="What is 2 + 2?"
        )
    
    @pytest.mark.asyncio
    async def test_simple_query(self, agent, context):
        """Test simple query processing."""
        response = await agent.process(context.query, context)
        
        assert response is not None
        assert response.status == "success"
        assert response.confidence > 0.5
        assert "4" in response.response
    
    @pytest.mark.asyncio
    async def test_empty_query(self, agent):
        """Test handling of empty query."""
        context = AgentContext(user_id="test_user", query="")
        response = await agent.process(context.query, context)
        
        assert response.status == "error"
    
    @pytest.mark.asyncio
    async def test_timeout_handling(self, agent, context, mocker):
        """Test timeout handling."""
        mocker.patch.object(
            agent, '_execute_chain',
            side_effect=TimeoutError("Request timed out")
        )
        
        response = await agent.process(context.query, context)
        
        assert response.status == "error"
        assert "timeout" in response.error.lower()
```

### Integration Test Template

```python
import pytest
from agents.orchestrator import AgentOrchestrator, ExecutionMode

class TestOrchestratorIntegration:
    """Integration tests for Agent Orchestrator."""
    
    @pytest.fixture
    async def orchestrator(self):
        """Create orchestrator with real agents."""
        orch = AgentOrchestrator()
        await orch.initialize()
        yield orch
        await orch.cleanup()
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_parallel_execution(self, orchestrator):
        """Test parallel agent execution."""
        result = await orchestrator.process(
            query="What is Python?",
            user_id="test_user",
            execution_mode=ExecutionMode.PARALLEL
        )
        
        assert result is not None
        assert len(result.metadata.get("agents_used", [])) > 1
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_fallback_on_failure(self, orchestrator, mocker):
        """Test fallback when primary agent fails."""
        # Mock primary agent to fail
        mocker.patch.object(
            orchestrator.agents["langchain"],
            'process',
            side_effect=Exception("Agent failed")
        )
        
        result = await orchestrator.process(
            query="Simple question",
            user_id="test_user"
        )
        
        assert result is not None
        assert "fallback" in result.metadata.get("notes", "")
```

### Performance Test Template

```python
import pytest
import asyncio
import time

class TestPerformance:
    """Performance tests for the agent system."""
    
    @pytest.mark.asyncio
    @pytest.mark.performance
    async def test_response_latency(self, orchestrator):
        """Test that responses are within acceptable latency."""
        start = time.time()
        
        await orchestrator.process(
            query="What is the capital of France?",
            user_id="test_user"
        )
        
        latency = time.time() - start
        assert latency < 5.0, f"Response took {latency}s, expected < 5s"
    
    @pytest.mark.asyncio
    @pytest.mark.performance
    async def test_concurrent_requests(self, orchestrator):
        """Test handling of concurrent requests."""
        queries = [
            "What is Python?",
            "Explain machine learning",
            "How does caching work?",
            "What is Docker?",
            "Explain microservices"
        ]
        
        start = time.time()
        
        tasks = [
            orchestrator.process(query=q, user_id=f"user_{i}")
            for i, q in enumerate(queries)
        ]
        
        results = await asyncio.gather(*tasks)
        
        total_time = time.time() - start
        
        assert all(r is not None for r in results)
        assert total_time < 15.0, "Concurrent requests too slow"
```

---

## Quick Reference Card

### Agent Task Checklist

- [ ] Define AgentContext with all required fields
- [ ] Choose appropriate execution mode
- [ ] Configure retry and fallback policies
- [ ] Set up caching if applicable
- [ ] Define error handling behavior
- [ ] Create appropriate prompts
- [ ] Add monitoring/logging
- [ ] Write unit tests
- [ ] Write integration tests

### Common Patterns

| Pattern | Use Case | Template |
|---------|----------|----------|
| Simple Query | Single agent, direct answer | Single Agent Task |
| Research | Multiple sources needed | Parallel Agent Task |
| Analysis | Step-by-step processing | Sequential Agent Task |
| Verification | Accuracy critical | Consensus Agent Task |

---

*Document Version: 1.0*  
*Last Updated: February 2, 2026*
