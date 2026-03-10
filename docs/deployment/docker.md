"""Docker deployment guide."""

# Docker Deployment

## Local Development

```bash
docker-compose up
```

This starts:
- Backend (FastAPI)
- Frontend (React)
- PostgreSQL
- Redis
- Qdrant

## Production

### Building Images

```bash
docker build -f backend/Dockerfile -t agentic-rag-backend:latest ./backend
docker build -f frontend/Dockerfile -t agentic-rag-frontend:latest ./frontend
```

### Running Production Environment

```bash
docker-compose -f infrastructure/docker-compose.prod.yml up -d
```

### Environment Variables

Create `.env` with production values:
```
DB_USER=prod_user
DB_PASSWORD=secure_password
SECRET_KEY=secure_key
QDRANT_API_KEY=qdrant_key
```

## Health Checks

```bash
# Check backend
curl http://localhost:8000/health

# Check frontend
curl http://localhost/health
```

## Logs

```bash
docker-compose logs -f backend
docker-compose logs -f frontend
```

## Database Migrations

```bash
docker-compose exec backend alembic upgrade head
```
