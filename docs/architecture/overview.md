"""System architecture overview."""

# Architecture Overview

## System Components

### 1. Multi-Agent System

Four specialized AI agents:
- **LangChain Agent**: General-purpose tasks
- **SQL RAG Agent**: Database queries
- **Personal Info Agent**: User-specific data
- **Web Search Agent**: External search (via MCP)

### 2. Orchestration Layer

- Sequential execution
- Parallel execution
- Circuit breaker pattern
- Error handling

### 3. Data Layer

- **PostgreSQL**: Relational data + pgvector
- **Qdrant**: Vector storage
- **Redis**: Caching

### 4. Services

- Vector store operations
- Embedding generation
- Text summarization
- Citation building
- Follow-up generation
- Hybrid search

### 5. API Layer

- REST endpoints
- Streaming responses
- Authentication (JWT)
- Rate limiting
- Guardrails (PII, jailbreak)

### 6. Frontend

- React UI
- Real-time chat
- Markdown rendering
- Citation display
- Follow-up suggestions

## Data Flow

1. User submits query
2. Authentication middleware validates request
3. Guardrails check for PII/jailbreak
4. Rate limiter checks quota
5. Query is processed by orchestrator
6. Agents execute (sequential or parallel)
7. Response is generated
8. Citations are built
9. Follow-ups are generated
10. Response is streamed to frontend

## Security

- JWT authentication
- Rate limiting per user
- PII detection and blocking
- Jailbreak prevention
- CORS configuration
