"""Application settings using Pydantic BaseSettings."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""

    # App
    app_name: str = "Technology Agentic RAG System"
    app_version: str = "0.1.0"
    debug: bool = False

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Database
    database_url: str = "postgresql://user:password@localhost:5432/agentic_rag"
    database_echo: bool = False

    # Vector DB
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: Optional[str] = None

    # Cache
    redis_url: str = "redis://localhost:6379"

    # Security
    secret_key: str = "your-secret-key-here"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # LLM
    llm_provider: str = "google"
    llm_model: str = "gemini-3-pro"
    llm_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    tavily_api_key: Optional[str] = None

    # MCP
    mcp_server_url: Optional[str] = None
    mcp_api_key: Optional[str] = None

    # LangSmith / LangChain
    langsmith_api_key: Optional[str] = None
    langsmith_project: str = "default"
    langchain_tracing_v2: Optional[str] = None
    langchain_project: Optional[str] = None
    langchain_api_key: Optional[str] = None
    
    # Frontend
    vite_api_url: Optional[str] = None

    class Config:
        """Pydantic config."""

        env_file = ".env"
        case_sensitive = False


settings = Settings()
