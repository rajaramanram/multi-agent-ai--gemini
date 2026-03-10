"""API endpoints documentation."""

# API Endpoints

## Authentication

### POST /auth/login
Login and get access token.

Request:
```json
{
  "username": "user",
  "password": "password"
}
```

Response:
```json
{
  "access_token": "token",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### POST /auth/logout
Logout and invalidate token.

## Chat

### POST /chat/message
Send a message and get response.

Request:
```json
{
  "message": "What is AI?",
  "conversation_id": "uuid",
  "include_followups": true
}
```

Response:
```json
{
  "message": "...",
  "conversation_id": "uuid",
  "citations": [...],
  "followup_questions": [...]
}
```

### GET /chat/history/{conversation_id}
Get conversation history.

## Search

### POST /search
Perform hybrid search.

Request:
```json
{
  "query": "search term",
  "limit": 10,
  "filters": {}
}
```

Response:
```json
{
  "results": [...],
  "total_count": 0
}
```

## Health

### GET /health
Health check endpoint.

### GET /health/ready
Readiness check endpoint.
