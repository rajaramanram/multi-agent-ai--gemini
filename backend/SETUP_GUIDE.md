# Technology Agentic RAG System - Setup Guide

## Prerequisites

- Python 3.10 or higher
- Docker and Docker Compose (recommended) OR local installations of PostgreSQL, Redis, and Qdrant
- Git
- At least one LLM API key (Google AI, OpenAI, or Anthropic)

## Quick Start

### 1. Clone the Repository

```bash
cd c:\New-Agentic-AI-Project\technology-agentic-rag
```

### 2. Set Up Python Environment

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Start External Services

#### Option A: Using Docker (Recommended)

```bash
# Start PostgreSQL
docker run -d --name postgres \
  -e POSTGRES_USER=user \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=agentic_rag \
  -p 5432:5432 \
  postgres:14

# Start Redis
docker run -d --name redis \
  -p 6379:6379 \
  redis:6

# Start Qdrant
docker run -d --name qdrant \
  -p 6333:6333 \
  qdrant/qdrant:latest
```

#### Option B: Local Installation

Install PostgreSQL, Redis, and Qdrant locally following their official documentation.

### 4. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env file with your configuration
# Required changes:
# - Add your LLM API key (GOOGLE_API_KEY, OPENAI_API_KEY, or ANTHROPIC_API_KEY)
# - Optionally add LANGSMITH_API_KEY for tracing
# - Update database URLs if not using default Docker setup
```

### 5. Initialize Database

```bash
# Run database migrations
alembic upgrade head
```

### 6. Start the Backend Server

```bash
# Development mode with auto-reload
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 7. Verify Installation

Open your browser and navigate to:
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health/detailed

## Configuration Details

### Environment Variables

See `.env.example` for all available configuration options. Key variables:

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `REDIS_URL` | Yes | Redis connection string |
| `QDRANT_URL` | Yes | Qdrant server URL |
| `SECRET_KEY` | Yes | JWT signing key (generate with `openssl rand -hex 32`) |
| `GOOGLE_API_KEY` | Yes* | Google AI API key |
| `OPENAI_API_KEY` | Yes* | OpenAI API key |
| `ANTHROPIC_API_KEY` | Yes* | Anthropic API key |
| `LANGSMITH_API_KEY` | No | LangSmith tracing key |

*At least one LLM API key is required

### Database Setup

The system uses PostgreSQL for storing:
- User accounts and authentication data
- Conversation history
- Application metadata

Run migrations to create tables:
```bash
alembic upgrade head
```

### Vector Database Setup

Qdrant is used for vector storage and similarity search. Collections are created automatically on first use.

## Testing the API

### Using Swagger UI

1. Navigate to http://localhost:8000/docs
2. Try the `/health/detailed` endpoint to verify all services are running
3. Use `/auth/login` to get an access token
4. Use the "Authorize" button to add your token
5. Test `/chat/message` to send a query

### Using cURL

```bash
# Health check
curl http://localhost:8000/health/detailed

# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "test", "password": "test"}'

# Chat (replace TOKEN with actual token from login)
curl -X POST http://localhost:8000/chat/message \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{"message": "What is Python?", "mode": "single"}'

# Search
curl -X POST http://localhost:8000/search/ \
  -H "Content-Type: application/json" \
  -d '{"query": "machine learning", "limit": 5}'
```

## Troubleshooting

### Database Connection Errors

- Verify PostgreSQL is running: `docker ps` or check local service
- Check connection string in `.env`
- Ensure database exists: `psql -U user -d agentic_rag`

### Redis Connection Errors

- Verify Redis is running: `docker ps` or check local service
- Test connection: `redis-cli ping` (should return PONG)

### Qdrant Connection Errors

- Verify Qdrant is running: `docker ps` or check local service
- Check Qdrant dashboard: http://localhost:6333/dashboard

### LLM API Errors

- Verify API key is correct in `.env`
- Check API key has sufficient quota/credits
- Verify network connectivity to LLM provider

### Import Errors

- Ensure virtual environment is activated
- Reinstall dependencies: `pip install -r requirements.txt`
- Check Python version: `python --version` (should be 3.10+)

## Development Workflow

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/unit/test_services.py
```

### Code Quality

```bash
# Format code
black backend

# Sort imports
isort backend

# Lint code
flake8 backend

# Type checking
mypy backend
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

## Production Deployment

### Security Checklist

- [ ] Change `SECRET_KEY` to a strong random value
- [ ] Set `DEBUG=false`
- [ ] Use HTTPS for all connections
- [ ] Restrict CORS origins in `main.py`
- [ ] Use environment-specific configuration
- [ ] Enable rate limiting
- [ ] Set up proper logging and monitoring
- [ ] Use managed database services with backups
- [ ] Rotate API keys regularly

### Performance Optimization

- Use multiple workers: `--workers 4`
- Enable connection pooling (already configured)
- Use Redis for caching (already configured)
- Monitor with LangSmith tracing
- Set up load balancing for high traffic

### Monitoring

- Check `/health/detailed` endpoint regularly
- Monitor LangSmith dashboard for trace insights
- Set up alerts for service failures
- Monitor database and Redis performance

## Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangChain Documentation](https://python.langchain.com/)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [LangSmith Documentation](https://docs.smith.langchain.com/)

## Support

For issues and questions:
1. Check the troubleshooting section above
2. Review the API documentation at `/docs`
3. Check application logs for error messages
4. Verify all services are running with `/health/detailed`
