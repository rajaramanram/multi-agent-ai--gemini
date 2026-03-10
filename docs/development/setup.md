"""Development setup guide."""

# Development Setup

## Prerequisites

- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- Git

## Installation

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
```

### Frontend

```bash
cd frontend
npm install
```

### Database & Services

```bash
docker-compose up -d
```

## Running Development Servers

### Backend

```bash
cd backend
uvicorn api.main:app --reload
```

### Frontend

```bash
cd frontend
npm run dev
```

## Testing

```bash
# Backend
cd backend
pytest -v

# Frontend
cd frontend
npm test
```

## Code Quality

```bash
# Linting
flake8 backend
eslint frontend/src

# Formatting
black backend
prettier --write frontend/src

# Type Checking
mypy backend
```

## Environment Variables

Copy `.env.example` to `.env` and update values as needed.
