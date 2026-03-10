"""FastAPI main application."""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

# TEMPORARILY DISABLED: Authentication removed to allow direct API access without JWT tokens
# from api.routes import auth, chat, health, search
from api.routes import chat, health, search, upload
from config.settings import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    # Startup
    logger.info("Starting Technology Agentic RAG System...")
    logger.info(f"Environment: {'DEBUG' if settings.debug else 'PRODUCTION'}")
    logger.info(f"LLM Provider: {settings.llm_provider}")
    logger.info(f"LLM Model: {settings.llm_model}")
    
    # Initialize services
    try:
        from services.cache_service import get_cache_service
        from config.vector_db import get_vector_db
        from utils.langsmith_tracer import get_tracer
        from agents.orchestrator import AgentOrchestrator
        from config.llm import get_llm_manager
        
        # Initialize cache service
        cache_service = get_cache_service()
        logger.info("Cache service initialized")
        
        # Initialize vector database
        vector_db = get_vector_db()
        logger.info("Vector database initialized")
        
        # Initialize tracer
        tracer = get_tracer()
        logger.info(f"LangSmith tracer initialized (enabled: {tracer.enabled})")
        
        # Pre-warm agent orchestrator to eliminate first-request delay
        logger.info("Pre-warming agent orchestrator...")
        try:
            llm_manager = get_llm_manager()
            llm_config = llm_manager.get_config("default")
            
            orchestrator = AgentOrchestrator(
                llm_config=llm_config,
                cache_service=cache_service
            )
            await orchestrator.initialize()
            
            # Store in app state for reuse
            app.state.orchestrator = orchestrator
            app.state.llm_manager = llm_manager
            app.state.cache_service = cache_service
            
            logger.info("✅ Agent orchestrator pre-warmed and ready!")
        except Exception as orch_error:
            logger.warning(f"Failed to pre-warm orchestrator: {orch_error}")
            logger.warning("Orchestrator will initialize on first request")
        
        # Ensure uploads directory exists
        upload_dir = os.path.join(os.getcwd(), "uploads")
        os.makedirs(upload_dir, exist_ok=True)
        logger.info(f"Uploads directory verified: {upload_dir}")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Technology Agentic RAG System...")
    try:
        # Close connections
        cache_service = get_cache_service()
        await cache_service.close()
        logger.info("Cache service closed")
        
        vector_db = get_vector_db()
        vector_db.close()
        logger.info("Vector database closed")
        
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


app = FastAPI(
    title="Technology Agentic RAG System",
    description="Multi-agent AI system with RAG capabilities for technology queries",
    version="0.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add trusted host middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "*"]  # In production, specify actual hosts
)

# Include routers with /api/v1 prefix to match frontend
app.include_router(health.router, prefix="/api/v1")
# TEMPORARILY DISABLED: Authentication removed to allow direct API access
# app.include_router(auth.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")
app.include_router(upload.router, prefix="/api/v1")

logger.info("All routes registered")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Technology Agentic RAG System API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/info")
async def info():
    """System information endpoint."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "debug": settings.debug
    }
