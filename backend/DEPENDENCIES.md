# Required Dependencies and Services

This document lists all required dependencies, external services, and API keys needed to run the Technology Agentic RAG System backend.

## External Services

### 1. PostgreSQL Database
- **Version**: 14.0 or higher
- **Purpose**: Primary database for storing users, conversations, and application data
- **Connection**: `postgresql://user:password@localhost:5432/agentic_rag`
- **Installation**:
  - **Docker**: `docker run -d --name postgres -e POSTGRES_PASSWORD=password -p 5432:5432 postgres:14`
  - **Local**: Download from https://www.postgresql.org/download/

### 2. Redis Cache
- **Version**: 6.0 or higher
- **Purpose**: Caching, session management, and token blacklisting
- **Connection**: `redis://localhost:6379`
- **Installation**:
  - **Docker**: `docker run -d --name redis -p 6379:6379 redis:6`
  - **Local**: Download from https://redis.io/download

### 3. Qdrant Vector Database
- **Version**: 1.7.0 or higher
- **Purpose**: Vector storage and similarity search for RAG
- **Connection**: `http://localhost:6333`
- **Installation**:
  - **Docker**: `docker run -d --name qdrant -p 6333:6333 qdrant/qdrant:latest`
  - **Local**: Download from https://qdrant.tech/documentation/quick-start/

## Required API Keys

### 1. LLM Provider API Key (Choose One)

#### Google AI (Gemini)
- **Required for**: Gemini models (gemini-1.5-pro, etc.)
- **Get API Key**: https://makersuite.google.com/app/apikey
- **Environment Variable**: `GOOGLE_API_KEY`
- **Free Tier**: Available

#### OpenAI
- **Required for**: GPT models (gpt-4, gpt-3.5-turbo, etc.)
- **Get API Key**: https://platform.openai.com/api-keys
- **Environment Variable**: `OPENAI_API_KEY`
- **Free Tier**: Limited credits for new accounts

#### Anthropic
- **Required for**: Claude models (claude-3-opus, etc.)
- **Get API Key**: https://console.anthropic.com/
- **Environment Variable**: `ANTHROPIC_API_KEY`
- **Free Tier**: Available for testing

### 2. LangSmith API Key (Optional but Recommended)
- **Required for**: Tracing, monitoring, and debugging LLM applications
- **Get API Key**: https://smith.langchain.com/
- **Environment Variable**: `LANGSMITH_API_KEY`
- **Free Tier**: Available with usage limits
- **Note**: If not provided, tracing will be disabled but the system will still function

## Python Dependencies

All Python dependencies are listed in `requirements.txt`. Key dependencies include:

### Core Framework
- `fastapi>=0.109.0` - Web framework
- `uvicorn[standard]>=0.27.0` - ASGI server
- `pydantic>=2.5.3` - Data validation

### Database
- `sqlalchemy>=2.0.25` - ORM
- `psycopg2-binary>=2.9.9` - PostgreSQL adapter
- `asyncpg==0.29.0` - Async PostgreSQL driver
- `alembic==1.13.1` - Database migrations

### Vector Database
- `qdrant-client>=1.7.0` - Qdrant client

### Caching
- `redis==5.0.1` - Redis client

### AI/ML
- `langchain>=0.1.4` - LangChain framework
- `langchain-google-genai==0.0.6` - Google AI integration
- `langgraph==0.0.20` - Agent graphs
- `openai>=1.10.0` - OpenAI client
- `sentence-transformers==2.3.1` - Embeddings

### Observability
- `langsmith==0.0.83` - LangSmith tracing

### Security
- `PyJWT==2.8.0` - JWT tokens
- `python-jose[cryptography]==3.3.0` - JWT with crypto
- `passlib[bcrypt]==1.7.4` - Password hashing

## Optional Dependencies

### PII Detection (Presidio)
- **Purpose**: Detect and redact personally identifiable information
- **Installation**: `pip install presidio-analyzer presidio-anonymizer`
- **Additional**: Requires spaCy model: `python -m spacy download en_core_web_sm`
- **Note**: If not installed, PII detection will be disabled

### NeMo Guardrails
- **Purpose**: Advanced content safety and guardrails
- **Installation**: `pip install nemoguardrails`
- **Note**: Optional, basic pattern matching is used if not available

## Installation Summary

### Quick Start with Docker Compose
```bash
# Start all external services
docker-compose up -d postgres redis qdrant
```

### Manual Installation
```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Install optional dependencies
pip install presidio-analyzer presidio-anonymizer
python -m spacy download en_core_web_sm

# 3. Start external services (Docker)
docker run -d --name postgres -e POSTGRES_PASSWORD=password -p 5432:5432 postgres:14
docker run -d --name redis -p 6379:6379 redis:6
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant:latest

# 4. Set up environment variables
cp .env.example .env
# Edit .env with your API keys

# 5. Run database migrations
alembic upgrade head

# 6. Start the server
uvicorn api.main:app --reload
```

## Minimum Requirements

- **Python**: 3.10 or higher
- **RAM**: 4GB minimum, 8GB recommended
- **Disk**: 10GB free space (for models and vector storage)
- **Network**: Internet connection for API calls

## Cost Considerations

### Free Tier Usage
- **PostgreSQL**: Free (self-hosted)
- **Redis**: Free (self-hosted)
- **Qdrant**: Free (self-hosted)
- **Google AI**: Free tier available
- **LangSmith**: Free tier with limits

### Estimated Monthly Costs (Production)
- **LLM API**: $10-$100 depending on usage
- **Cloud Database**: $20-$50 (if using managed services)
- **LangSmith**: Free to $50 depending on trace volume

## Security Notes

1. **Never commit API keys** to version control
2. **Rotate API keys** regularly
3. **Use environment-specific** configurations
4. **Enable rate limiting** in production
5. **Use HTTPS** for all external communications
6. **Implement proper** access controls for databases
