# Technology Agentic RAG - Workflow Guide

## Overview

This document describes the complete workflow of the Technology Agentic RAG system, from user query to final response generation.

---

## Table of Contents

1. [System Architecture Flow](#system-architecture-flow)
2. [Query Processing Pipeline](#query-processing-pipeline)
3. [Agent Selection & Routing](#agent-selection--routing)
4. [Execution Modes](#execution-modes)
5. [Response Generation](#response-generation)
6. [Error Handling & Fallbacks](#error-handling--fallbacks)
7. [Caching Strategy](#caching-strategy)
8. [Integration Workflows](#integration-workflows)

---

## System Architecture Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           USER REQUEST                                   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                           API GATEWAY                                    │
│  • Authentication (JWT)                                                  │
│  • Rate Limiting                                                         │
│  • Request Validation                                                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        AGENT ORCHESTRATOR                                │
│  • Query Analysis                                                        │
│  • Agent Selection                                                       │
│  • Execution Mode Selection                                              │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
            ┌───────────┐   ┌───────────┐   ┌───────────┐
            │ LangChain │   │  SQL RAG  │   │    Web    │
            │   Agent   │   │   Agent   │   │  Search   │
            └───────────┘   └───────────┘   └───────────┘
                    │               │               │
                    └───────────────┼───────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       RESPONSE AGGREGATION                               │
│  • Result Merging                                                        │
│  • Citation Building                                                     │
│  • Follow-up Generation                                                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         FINAL RESPONSE                                   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Query Processing Pipeline

### Step 1: Request Reception

```python
# API receives the user request
POST /api/v1/chat
{
    "message": "User query here",
    "conversation_id": "optional-uuid",
    "user_id": "user-identifier",
    "options": {
        "stream": true,
        "include_sources": true
    }
}
```

### Step 2: Authentication & Validation

1. **JWT Token Validation**: Verify user authentication
2. **Rate Limit Check**: Ensure user hasn't exceeded limits
3. **Input Sanitization**: Clean and validate input
4. **Context Loading**: Load conversation history if exists

### Step 3: Query Analysis

The orchestrator analyzes the query to determine:

| Analysis Type | Purpose | Example |
|--------------|---------|---------|
| Intent Detection | Determine query purpose | "search", "calculate", "lookup" |
| Domain Classification | Identify subject area | "database", "web", "personal" |
| Complexity Assessment | Gauge query difficulty | Simple, Medium, Complex |
| Keyword Extraction | Extract key terms | Technologies, names, dates |

```python
# Query analysis process
analysis = await orchestrator.analyze_query(query, context)
# Returns: QueryAnalysis(intent, domain, complexity, keywords, confidence)
```

### Step 4: Cache Check

Before agent execution, check for cached responses:

```python
cache_key = f"query:{hash(query)}:user:{user_id}"
cached_response = await cache_service.get(cache_key)
if cached_response:
    return cached_response  # Fast path
```

---

## Agent Selection & Routing

### Available Agents

| Agent | Specialty | Use Case |
|-------|-----------|----------|
| **LangChainAgent** | General reasoning, calculations | Complex multi-step tasks |
| **SQLRAGAgent** | Database queries | Structured data retrieval |
| **PersonalInfoAgent** | User-specific data | Personal document RAG |
| **WebSearchAgent** | Real-time information | Current events, live data |

### Routing Rules

```python
ROUTING_RULES = {
    # Domain-based routing
    "database": ["sql_rag"],
    "personal": ["personal_info"],
    "current_events": ["web_search"],
    "general": ["langchain"],
    
    # Keyword-based routing
    "sql": ["sql_rag"],
    "my documents": ["personal_info"],
    "latest news": ["web_search"],
    
    # Complexity-based routing
    "complex": ["langchain", "sql_rag"],  # Multiple agents
}
```

### Routing Decision Flow

```
Query → Keyword Match? ─Yes→ Route to specific agent(s)
           │
           No
           │
           ▼
    Domain Match? ─Yes→ Route to domain agent(s)
           │
           No
           │
           ▼
    Complexity High? ─Yes→ Multi-agent execution
           │
           No
           │
           ▼
    Default to LangChain Agent
```

---

## Execution Modes

### 1. SINGLE Mode

Execute one agent and return its response.

```python
# Best for: Simple, well-defined queries
mode = ExecutionMode.SINGLE

async def execute_single(query, agent):
    response = await agent.process(query, context)
    return response
```

**When to Use:**
- Clear single-domain queries
- Speed is priority
- Low complexity queries

### 2. SEQUENTIAL Mode

Execute agents one after another, passing context.

```python
# Best for: Multi-step reasoning
mode = ExecutionMode.SEQUENTIAL

async def execute_sequential(query, agents):
    context = {}
    for agent in agents:
        response = await agent.process(query, context)
        context["previous_response"] = response
    return final_response
```

**Flow:**
```
Agent A → Response A → Agent B (with A's context) → Response B → Final
```

**When to Use:**
- Step-by-step reasoning required
- Each step builds on previous
- Data transformation pipelines

### 3. PARALLEL Mode

Execute multiple agents simultaneously.

```python
# Best for: Gathering diverse information
mode = ExecutionMode.PARALLEL

async def execute_parallel(query, agents):
    tasks = [agent.process(query, context) for agent in agents]
    responses = await asyncio.gather(*tasks, return_exceptions=True)
    return aggregate_responses(responses)
```

**Flow:**
```
        ┌→ Agent A → Response A ─┐
Query ──┼→ Agent B → Response B ─┼→ Aggregate → Final
        └→ Agent C → Response C ─┘
```

**When to Use:**
- Multiple perspectives needed
- Independent data sources
- Speed with comprehensive coverage

### 4. CONSENSUS Mode

Multiple agents vote on the best answer.

```python
# Best for: High-stakes decisions
mode = ExecutionMode.CONSENSUS

async def execute_consensus(query, agents):
    responses = await execute_parallel(query, agents)
    scored_responses = score_and_rank(responses)
    return select_best_or_synthesize(scored_responses)
```

**When to Use:**
- Accuracy is critical
- Conflicting information expected
- Verification required

---

## Response Generation

### Step 1: Raw Response Collection

```python
raw_responses = [
    AgentResponse(
        agent_name="langchain",
        response="...",
        confidence=0.85,
        sources=[...],
        metadata={...}
    ),
    # ... more responses
]
```

### Step 2: Response Aggregation

```python
# Merge responses based on execution mode
if mode == ExecutionMode.PARALLEL:
    merged = merge_parallel_responses(raw_responses)
elif mode == ExecutionMode.SEQUENTIAL:
    merged = chain_sequential_responses(raw_responses)
elif mode == ExecutionMode.CONSENSUS:
    merged = consensus_vote(raw_responses)
```

### Step 3: Citation Building

```python
# Add citations to response
citation_builder = CitationBuilder(style=CitationStyle.INLINE)
for source in all_sources:
    citation_builder.add_source(source)

final_response = citation_builder.build_response_with_citations(
    response_text=merged_response,
    search_results=all_sources
)
```

### Step 4: Follow-up Generation

```python
# Generate relevant follow-up questions
followups = await followup_generator.generate_followups(
    response=final_response,
    context=conversation_context,
    num_questions=3
)
```

### Step 5: Final Response Assembly

```python
final_output = {
    "response": final_response,
    "citations": citations,
    "sources": formatted_sources,
    "follow_up_questions": followups,
    "metadata": {
        "agents_used": ["langchain", "sql_rag"],
        "execution_mode": "parallel",
        "processing_time_ms": 1250,
        "confidence": 0.87
    }
}
```

---

## Error Handling & Fallbacks

### Error Hierarchy

```
Level 1: Agent-level retry (3 attempts)
    │
    ▼ (if all retries fail)
Level 2: Fallback to alternative agent
    │
    ▼ (if fallback fails)
Level 3: Graceful degradation with partial response
    │
    ▼ (if no valid response)
Level 4: Error response with helpful message
```

### Circuit Breaker Pattern

```python
# Prevent cascading failures
circuit_breaker = CircuitBreaker(
    failure_threshold=5,
    recovery_timeout=60,
    half_open_requests=3
)

@circuit_breaker
async def call_external_service():
    # Protected call
    pass
```

### Fallback Configuration

```python
AGENT_FALLBACKS = {
    "langchain": ["sql_rag", "web_search"],
    "sql_rag": ["langchain"],
    "web_search": ["langchain"],
    "personal_info": ["langchain"]
}
```

---

## Caching Strategy

### Cache Layers

| Layer | TTL | Purpose |
|-------|-----|---------|
| L1: Query Cache | 5 min | Exact query matches |
| L2: Embedding Cache | 24 hr | Vector embeddings |
| L3: Document Cache | 1 hr | Retrieved documents |
| L4: Response Cache | 15 min | Agent responses |

### Cache Keys

```python
# Query-based key
query_key = f"query:{md5(query)}:user:{user_id}"

# Embedding key
embedding_key = f"embed:{md5(text)}:model:{model_name}"

# Document key
doc_key = f"doc:{collection}:{doc_id}"
```

### Cache Invalidation

```python
# Invalidate on document update
await cache_service.invalidate_pattern(f"doc:{collection}:*")

# Invalidate user-specific cache
await cache_service.invalidate_pattern(f"*:user:{user_id}")
```

---

## Integration Workflows

### Workflow 1: Simple Q&A

```
User Query → Cache Check → LangChain Agent → Response → Cache Store → Return
```

**Duration:** ~1-2 seconds

### Workflow 2: Database Query

```
User Query → SQL Intent Detection → SQL RAG Agent → Query Execution 
    → Result Formatting → Citation Building → Response
```

**Duration:** ~2-4 seconds

### Workflow 3: Research Query

```
User Query → Parallel Execution:
    ├── Web Search Agent (current info)
    ├── LangChain Agent (reasoning)
    └── Personal Info Agent (user docs)
    → Response Aggregation → Synthesis → Follow-ups → Response
```

**Duration:** ~3-6 seconds

### Workflow 4: Complex Analysis

```
User Query → Sequential Execution:
    1. SQL RAG (fetch data)
    2. LangChain (analyze data)
    3. Web Search (verify findings)
    → Consensus Building → Citation → Response
```

**Duration:** ~5-10 seconds

---

## Monitoring & Observability

### Metrics Tracked

- Query latency (p50, p95, p99)
- Agent success/failure rates
- Cache hit/miss ratios
- Token usage per query
- Error rates by type

### Logging Format

```json
{
    "timestamp": "2026-02-02T10:30:00Z",
    "trace_id": "abc-123",
    "query_id": "query-456",
    "user_id": "user-789",
    "agents_used": ["langchain", "sql_rag"],
    "execution_mode": "parallel",
    "latency_ms": 1250,
    "cache_hit": false,
    "status": "success"
}
```

---

## Best Practices

### Do's ✅

1. Always check cache before agent execution
2. Use appropriate execution mode for query type
3. Implement proper error handling at each level
4. Log all agent interactions for debugging
5. Set reasonable timeouts for external calls

### Don'ts ❌

1. Don't bypass the orchestrator for direct agent calls
2. Don't cache sensitive personal information indefinitely
3. Don't ignore agent confidence scores
4. Don't skip input validation
5. Don't hardcode routing rules (use configuration)

---

## Quick Reference

| Query Type | Recommended Mode | Primary Agent | Fallback |
|------------|-----------------|---------------|----------|
| Calculations | SINGLE | LangChain | - |
| Database lookup | SINGLE | SQL RAG | LangChain |
| Personal docs | SINGLE | Personal Info | LangChain |
| Current events | SINGLE | Web Search | LangChain |
| Research | PARALLEL | All | - |
| Verification | CONSENSUS | Multiple | - |
| Multi-step | SEQUENTIAL | LangChain + Others | - |

---

*Document Version: 1.0*  
*Last Updated: February 2, 2026*
