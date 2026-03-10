# Required Keys and Applications Summary

## Quick Reference

This document provides a quick summary of all required external services and API keys needed to run the Technology Agentic RAG System.

## Required Applications/Services

### 1. **PostgreSQL** (Required)
- **Purpose**: Primary database
- **Version**: 14.0+
- **Installation**: Docker or local
- **Docker Command**:
  ```bash
  docker run -d --name postgres -e POSTGRES_PASSWORD=password -p 5432:5432 postgres:14
  ```
- **Connection**: `postgresql://user:password@localhost:5432/agentic_rag`

### 2. **Redis** (Required)
- **Purpose**: Caching and session management
- **Version**: 6.0+
- **Installation**: Docker or local
- **Docker Command**:
  ```bash
  docker run -d --name redis -p 6379:6379 redis:6
  ```
- **Connection**: `redis://localhost:6379`

### 3. **Qdrant** (Required)
- **Purpose**: Vector database for RAG
- **Version**: 1.7.0+
- **Installation**: Docker or local
- **Docker Command**:
  ```bash
  docker run -d --name qdrant -p 6333:6333 qdrant/qdrant:latest
  ```
- **Connection**: `http://localhost:6333`

## Required API Keys

### LLM Provider (Choose ONE)

#### Option 1: **Google AI (Gemini)** ⭐ Recommended
- **Get Key**: https://makersuite.google.com/app/apikey
- **Environment Variable**: `GOOGLE_API_KEY`
- **Models**: gemini-1.5-pro, gemini-1.5-flash
- **Free Tier**: ✅ Yes
- **Cost**: Free tier available, then pay-as-you-go

#### Option 2: **OpenAI**
- **Get Key**: https://platform.openai.com/api-keys
- **Environment Variable**: `OPENAI_API_KEY`
- **Models**: gpt-4, gpt-3.5-turbo
- **Free Tier**: Limited credits for new accounts
- **Cost**: Pay-as-you-go

#### Option 3: **Anthropic (Claude)**
- **Get Key**: https://console.anthropic.com/
- **Environment Variable**: `ANTHROPIC_API_KEY`
- **Models**: claude-3-opus, claude-3-sonnet
- **Free Tier**: ✅ Yes (testing)
- **Cost**: Pay-as-you-go

## Optional API Keys

### **LangSmith** (Highly Recommended)
- **Purpose**: Tracing, monitoring, and debugging
- **Get Key**: https://smith.langchain.com/
- **Environment Variable**: `LANGSMITH_API_KEY`
- **Free Tier**: ✅ Yes (with limits)
- **Cost**: Free tier, then $39/month for pro
- **Note**: System works without this, but tracing will be disabled

## Environment Variables Checklist

Create a `.env` file with these variables:

```bash
# Required
DATABASE_URL=postgresql://user:password@localhost:5432/agentic_rag
REDIS_URL=redis://localhost:6379
QDRANT_URL=http://localhost:6333
SECRET_KEY=<generate-with-openssl-rand-hex-32>

# Required - Choose ONE LLM provider
GOOGLE_API_KEY=<your-key-here>
# OR
OPENAI_API_KEY=<your-key-here>
# OR
ANTHROPIC_API_KEY=<your-key-here>

# LLM Configuration
LLM_PROVIDER=google  # or openai, anthropic
LLM_MODEL=gemini-1.5-pro  # or gpt-4, claude-3-opus

# Optional but recommended
LANGSMITH_API_KEY=<your-key-here>
LANGSMITH_PROJECT=technology-agentic-rag
```

## Quick Setup Commands

```bash
# 1. Start all services with Docker
docker run -d --name postgres -e POSTGRES_PASSWORD=password -p 5432:5432 postgres:14
docker run -d --name redis -p 6379:6379 redis:6
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant:latest

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Copy and configure environment
cp .env.example .env
# Edit .env with your API keys

# 4. Run migrations
alembic upgrade head

# 5. Start server
uvicorn api.main:app --reload
```

## Verification

After setup, verify all services are running:

```bash
# Check health endpoint
curl http://localhost:8000/health/detailed
```

Expected response should show all services as "healthy":
- PostgreSQL: ✅
- Redis: ✅
- Qdrant: ✅
- LLM: ✅

## Cost Estimate

### Free Tier (Development)
- PostgreSQL: Free (self-hosted)
- Redis: Free (self-hosted)
- Qdrant: Free (self-hosted)
- Google AI: Free tier available
- LangSmith: Free tier (5K traces/month)
- **Total**: $0/month

### Production (Low Traffic)
- Managed PostgreSQL: ~$20/month
- Managed Redis: ~$15/month
- Managed Qdrant: ~$25/month
- LLM API: ~$20-50/month
- LangSmith Pro: $39/month
- **Total**: ~$120-150/month

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Can't connect to PostgreSQL | Check Docker: `docker ps`, verify port 5432 |
| Can't connect to Redis | Check Docker: `docker ps`, test: `redis-cli ping` |
| Can't connect to Qdrant | Check Docker: `docker ps`, visit http://localhost:6333/dashboard |
| LLM API errors | Verify API key, check quota/credits |
| Import errors | Activate venv, reinstall: `pip install -r requirements.txt` |

## Next Steps

1. ✅ Install required applications (PostgreSQL, Redis, Qdrant)
2. ✅ Get at least one LLM API key
3. ✅ Optionally get LangSmith API key
4. ✅ Configure `.env` file
5. ✅ Run setup commands
6. ✅ Verify with health check
7. ✅ Test API endpoints at http://localhost:8000/docs

For detailed instructions, see `SETUP_GUIDE.md`.
