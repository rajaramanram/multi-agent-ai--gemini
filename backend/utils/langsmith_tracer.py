"""LangSmith tracing integration."""

import logging
import os
from contextlib import asynccontextmanager
from typing import Optional, Dict, Any
from uuid import uuid4

from config.settings import settings

logger = logging.getLogger(__name__)

# Try to import LangSmith, but make it optional
try:
    from langsmith import Client
    from langsmith.run_helpers import traceable
    LANGSMITH_AVAILABLE = True
except ImportError:
    logger.warning("LangSmith not available. Tracing will be disabled.")
    LANGSMITH_AVAILABLE = False
    Client = None
    traceable = None


class LangSmithTracer:
    """Tracer for LangSmith integration."""

    def __init__(self, api_key: Optional[str] = None, project: Optional[str] = None):
        """Initialize LangSmith tracer.

        Args:
            api_key: LangSmith API key (uses settings if not provided)
            project: LangSmith project name (uses settings if not provided)
        """
        self.api_key = api_key or settings.langsmith_api_key
        self.project = project or settings.langsmith_project
        self.client: Optional[Client] = None
        self.enabled = False
        
        # Initialize LangSmith client if API key is available
        if self.api_key and LANGSMITH_AVAILABLE:
            try:
                # Set environment variables for LangSmith
                os.environ["LANGCHAIN_TRACING_V2"] = "true"
                os.environ["LANGCHAIN_API_KEY"] = self.api_key
                os.environ["LANGCHAIN_PROJECT"] = self.project
                
                self.client = Client(api_key=self.api_key)
                self.enabled = True
                logger.info(f"LangSmith tracer initialized for project: {self.project}")
            except Exception as e:
                logger.warning(f"Failed to initialize LangSmith client: {e}. Tracing disabled.")
                self.enabled = False
        else:
            if not self.api_key:
                logger.info("LangSmith API key not provided. Tracing disabled.")
            if not LANGSMITH_AVAILABLE:
                logger.info("LangSmith library not available. Tracing disabled.")

    async def start_trace(self, name: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Start a new trace.

        Args:
            name: Trace name
            metadata: Optional metadata

        Returns:
            Trace ID
        """
        trace_id = str(uuid4())
        
        if not self.enabled:
            logger.debug(f"Tracing disabled. Would have started trace: {name}")
            return trace_id
        
        try:
            # Create a run in LangSmith, passing the pre-generated ID
            run = self.client.create_run(
                id=trace_id,
                name=name,
                run_type="chain",
                inputs=metadata or {},
                project_name=self.project
            )
            # Use pre-generated trace_id as primary, fallback to run.id only if create_run returned something
            if run and hasattr(run, 'id'):
                trace_id = str(run.id)
            
            logger.info(f"Started trace '{name}' with ID: {trace_id}")
            return trace_id
        except Exception as e:
            logger.error(f"Failed to start trace '{name}': {e}")
            return trace_id

    async def end_trace(self, trace_id: str, outputs: Optional[Dict[str, Any]] = None) -> None:
        """End a trace.

        Args:
            trace_id: Trace ID
            outputs: Optional output data
        """
        if not self.enabled:
            logger.debug(f"Tracing disabled. Would have ended trace: {trace_id}")
            return
        
        try:
            # Update the run with outputs
            self.client.update_run(
                run_id=trace_id,
                outputs=outputs or {},
                end_time=None  # Will use current time
            )
            logger.info(f"Ended trace: {trace_id}")
        except Exception as e:
            logger.error(f"Failed to end trace '{trace_id}': {e}")

    async def log_event(
        self,
        trace_id: str,
        event_name: str,
        data: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log event to trace.

        Args:
            trace_id: Trace ID
            event_name: Event name
            data: Optional event data
        """
        if not self.enabled:
            logger.debug(f"Tracing disabled. Would have logged event '{event_name}' to trace: {trace_id}")
            return
        
        try:
            # Create a child run for the event
            self.client.create_run(
                name=event_name,
                run_type="tool",
                inputs=data or {},
                parent_run_id=trace_id,
                project_name=self.project
            )
            logger.info(f"Logged event '{event_name}' to trace: {trace_id}")
        except Exception as e:
            logger.error(f"Failed to log event '{event_name}' to trace '{trace_id}': {e}")

    @asynccontextmanager
    async def trace(self, name: str, metadata: Optional[Dict[str, Any]] = None):
        """Context manager for automatic trace lifecycle.
        
        Args:
            name: Trace name
            metadata: Optional metadata
            
        Yields:
            Trace ID
            
        Example:
            async with tracer.trace("my_operation", {"user_id": "123"}) as trace_id:
                # Do work
                await tracer.log_event(trace_id, "step_1", {"data": "value"})
        """
        trace_id = await self.start_trace(name, metadata)
        try:
            yield trace_id
        except Exception as e:
            logger.error(f"Error in traced operation '{name}': {e}")
            if self.enabled:
                await self.log_event(trace_id, "error", {"error": str(e)})
            raise
        finally:
            await self.end_trace(trace_id)


# Global tracer instance
_tracer: Optional[LangSmithTracer] = None


def get_tracer() -> LangSmithTracer:
    """Get global LangSmith tracer instance.
    
    Returns:
        LangSmithTracer instance
    """
    global _tracer
    if _tracer is None:
        _tracer = LangSmithTracer()
    return _tracer


def trace_function(name: Optional[str] = None):
    """Decorator for tracing async functions.
    
    Args:
        name: Optional custom trace name (uses function name if not provided)
        
    Example:
        @trace_function("my_operation")
        async def my_function(arg1, arg2):
            return result
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            tracer = get_tracer()
            trace_name = name or func.__name__
            
            metadata = {
                "function": func.__name__,
                "args": str(args)[:100],  # Limit length
                "kwargs": str(kwargs)[:100]
            }
            
            async with tracer.trace(trace_name, metadata) as trace_id:
                result = await func(*args, **kwargs)
                await tracer.log_event(trace_id, "completed", {"result_type": type(result).__name__})
                return result
        
        return wrapper
    return decorator
