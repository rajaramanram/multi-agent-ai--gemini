# Technology Agentic RAG System

Multi-agent AI system with Retrieval-Augmented Generation (RAG) capabilities.

## Features

- **Multi-Agent System**: 4 specialized AI agents
- **RAG Capabilities**: Vector and SQL-based retrieval
- **Streaming Responses**: Real-time response streaming
- **Citation System**: Automatic source attribution
- **Orchestration**: Sequential and parallel agent execution
- **Security**: JWT authentication, rate limiting, guardrails
- **Observability**: LangSmith tracing, metrics collection

## Quick Start

### Development

```bash
# Clone the repository
git clone <repository-url>
cd technology-agentic-rag

# Set up environment
cp .env.example .env

# Start services
docker-compose up -d

# Install dependencies
cd backend && pip install -r requirements-dev.txt
cd frontend && npm install
```

### Running Tests

```bash
cd backend
pytest

cd ../frontend
npm test
```

## Architecture

### Backend (Python/FastAPI)
- **Agents**: LangChain, SQL RAG, Personal Info RAG
- **Services**: Vector store, embedding, cache, summarization
- **Middleware**: Authentication, rate limiting, guardrails
- **Database**: PostgreSQL with pgvector
- **Vector Store**: Qdrant

### Frontend (React/TypeScript)
- **State Management**: Zustand
- **Styling**: Tailwind CSS
- **Markdown**: react-markdown
- **HTTP Client**: Axios with streaming

## Project Structure

```
technology-agentic-rag/
├── backend/          # Python FastAPI backend
├── frontend/         # React TypeScript frontend
├── mcp-server/       # MCP web search server
├── infrastructure/   # Docker, K8s, Terraform configs
├── scripts/          # Utility scripts
├── docs/             # Documentation
└── .github/          # GitHub workflows
```

## Documentation

- [Setup Guide](docs/development/setup.md)
- [API Documentation](docs/api/endpoints.md)
- [Architecture Overview](docs/architecture/overview.md)
- [Deployment Guide](docs/deployment/docker.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md)

## License

See [LICENSE](LICENSE)
