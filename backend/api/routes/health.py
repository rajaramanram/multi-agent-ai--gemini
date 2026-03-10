"""Health check endpoints."""

import logging
from typing import Dict, Any

from fastapi import APIRouter

from config.database import DatabaseConfig
from config.settings import settings
from config.vector_db import get_vector_db
from services.cache_service import get_cache_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/")
async def health() -> Dict[str, Any]:
    """Basic health check endpoint.

    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": "Technology Agentic RAG System",
        "version": "0.1.0"
    }


@router.get("/detailed")
async def detailed_health() -> Dict[str, Any]:
    """Detailed health check with dependency status.

    Returns:
        Detailed health status for all services
    """
    health_status = {
        "status": "healthy",
        "services": {}
    }
    
    overall_healthy = True
    
    # Check PostgreSQL
    try:
        db_config = DatabaseConfig(settings.database_url)
        # Try to create a session
        session_gen = db_config.get_db()
        session = next(session_gen)
        session.close()
        health_status["services"]["postgresql"] = {
            "status": "healthy",
            "url": settings.database_url.split("@")[-1]  # Hide credentials
        }
        logger.info("PostgreSQL health check passed")
    except Exception as e:
        health_status["services"]["postgresql"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        overall_healthy = False
        logger.error(f"PostgreSQL health check failed: {e}")
    
    # Check Redis
    try:
        cache_service = get_cache_service()
        is_healthy = await cache_service.health_check()
        if is_healthy:
            health_status["services"]["redis"] = {
                "status": "healthy",
                "url": settings.redis_url.split("@")[-1]  # Hide credentials
            }
            logger.info("Redis health check passed")
        else:
            health_status["services"]["redis"] = {
                "status": "unhealthy",
                "error": "Connection failed"
            }
            overall_healthy = False
    except Exception as e:
        health_status["services"]["redis"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        overall_healthy = False
        logger.error(f"Redis health check failed: {e}")
    
    # Check Qdrant
    try:
        vector_db = get_vector_db()
        is_healthy = await vector_db.health_check()
        if is_healthy:
            health_status["services"]["qdrant"] = {
                "status": "healthy",
                "url": settings.qdrant_url
            }
            logger.info("Qdrant health check passed")
        else:
            health_status["services"]["qdrant"] = {
                "status": "unhealthy",
                "error": "Connection failed"
            }
            overall_healthy = False
    except Exception as e:
        health_status["services"]["qdrant"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        overall_healthy = False
        logger.error(f"Qdrant health check failed: {e}")
    
    # Check LLM configuration
    try:
        from config.llm import get_llm_manager
        llm_manager = get_llm_manager()
        llm_config = llm_manager.get_config("default")
        health_status["services"]["llm"] = {
            "status": "healthy",
            "provider": settings.llm_provider,
            "model": settings.llm_model
        }
        logger.info("LLM configuration check passed")
    except Exception as e:
        health_status["services"]["llm"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        overall_healthy = False
        logger.error(f"LLM configuration check failed: {e}")
    
    # Set overall status
    health_status["status"] = "healthy" if overall_healthy else "degraded"
    
    return health_status
