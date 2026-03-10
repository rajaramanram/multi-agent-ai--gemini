"""Chat endpoints for streaming conversations."""

import logging
from typing import Optional, List, Dict, Any
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from agents.orchestrator import AgentOrchestrator, ExecutionMode, AgentContext
from config.llm import get_llm_manager
from services.cache_service import get_cache_service
from utils.langsmith_tracer import get_tracer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatMessage(BaseModel):
    """Chat message model."""
    role: str
    content: str


class ChatRequest(BaseModel):
    """Chat request model."""

    message: str
    conversation_id: Optional[str] = None
    user_id: Optional[str] = None
    mode: str = "single"  # single, parallel, sequential
    attachments: Optional[List[Dict[str, Any]]] = None


class ChatResponse(BaseModel):
    """Chat response model."""

    message: str
    conversation_id: str
    agent_used: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest) -> ChatResponse:
    """Send a chat message and get AI response.

    Args:
        request: Chat request with message and optional conversation_id

    Returns:
        Chat response with AI-generated message

    Raises:
        HTTPException: If processing fails
    """
    try:
        tracer = get_tracer()
        
        # Generate or use existing conversation ID
        conversation_id = request.conversation_id or str(uuid4())
        
        # Start trace
        trace_id = await tracer.start_trace(
            "chat_message",
            {
                "conversation_id": conversation_id,
                "user_id": request.user_id or "anonymous",
                "mode": request.mode
            }
        )
        
        try:
            # Define cache service early for scope
            cache_service = get_cache_service()
            
            # Try to use pre-warmed orchestrator from app state
            from fastapi import Request
            orchestrator = None
            
            # Get orchestrator from app state if available
            try:
                from api.main import app
                if hasattr(app.state, 'orchestrator'):
                    orchestrator = app.state.orchestrator
                    logger.info("Using pre-warmed orchestrator")
            except:
                pass
            
            # Fallback: Initialize orchestrator if not pre-warmed
            local_orchestrator = False
            if orchestrator is None:
                logger.info("Pre-warmed orchestrator not available, initializing new instance")
                llm_manager = get_llm_manager()
                llm_config = llm_manager.get_config("default")
                
                orchestrator = AgentOrchestrator(
                    llm_config=llm_config,
                    cache_service=cache_service
                )
                await orchestrator.initialize()
                local_orchestrator = True
            
            # Create agent context - use session_id instead of conversation_id
            context = AgentContext(
                user_id=request.user_id or "anonymous",
                session_id=conversation_id,
                metadata={"source": "chat_api"}
            )
            
            # Determine execution mode
            mode_map = {
                "single": ExecutionMode.SINGLE,
                "parallel": ExecutionMode.PARALLEL,
                "sequential": ExecutionMode.SEQUENTIAL
            }
            execution_mode = mode_map.get(request.mode, ExecutionMode.SINGLE)
            
            await tracer.log_event(trace_id, "orchestrator_execute", {"mode": request.mode})
            
            # Execute query through orchestrator
            response = await orchestrator.execute(
                query=request.message,
                context=context,
                mode=execution_mode,
                attachments=request.attachments
            )
            
            # Extract response
            ai_message = response.primary_response.response
            # Use agent_name from response or routing decision agent type
            agent_used = "unknown"
            if response.routing_decision:
                agent_used = response.routing_decision.agent_type.value
            elif response.primary_response:
                agent_used = response.primary_response.agent_name
            
            # Save conversation to cache (in production, save to database)
            cache_key = f"conversation:{conversation_id}"
            conversation_data = await cache_service.get(cache_key) or []
            
            conversation_data.append({
                "role": "user",
                "content": request.message
            })
            conversation_data.append({
                "role": "assistant",
                "content": ai_message,
                "agent": agent_used
            })
            
            await cache_service.set(cache_key, conversation_data, ttl=3600)
            
            await tracer.log_event(trace_id, "response_generated", {
                "agent": agent_used,
                "response_length": len(ai_message)
            })
            
            logger.info(f"Chat message processed for conversation {conversation_id}")
            
            return ChatResponse(
                message=ai_message,
                conversation_id=conversation_id,
                agent_used=agent_used,
                metadata=response.metadata
            )
            
        finally:
            if trace_id:
                await tracer.end_trace(trace_id)
            # Clean up local orchestrator to prevent resource leaks (DB pools, etc.)
            if locals().get("local_orchestrator") and orchestrator:
                await orchestrator.cleanup_all()
            
    except Exception as e:
        logger.error(f"Chat message processing failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process message: {str(e)}"
        )


@router.post("/stream")
async def stream_message(request: ChatRequest):
    """Stream a chat message response using Server-Sent Events.
    
    Args:
        request: Chat request with message and optional conversation_id
        
    Returns:
        StreamingResponse with SSE format
    """
    from fastapi.responses import StreamingResponse
    import asyncio
    import json
    
    async def generate():
        try:
            tracer = get_tracer()
            
            # Generate or use existing conversation ID
            conversation_id = request.conversation_id or str(uuid4())
            
            # Start trace (handle optional tracing)
            trace_id = None
            try:
                trace_id = await tracer.start_trace(
                    "chat_stream",
                    {
                        "conversation_id": conversation_id,
                        "user_id": request.user_id or "anonymous",
                        "mode": request.mode
                    }
                )
            except Exception as trace_error:
                logger.warning(f"Failed to start trace: {trace_error}")
            
            # Send initial connection message
            yield f"data: {json.dumps({'type': 'connected', 'conversation_id': conversation_id})}\n\n"
            
            # Define cache service early for scope
            cache_service = get_cache_service()
            
            # Try to use pre-warmed orchestrator from app state
            orchestrator = None
            
            # Get orchestrator from app state if available
            try:
                from api.main import app
                if hasattr(app.state, 'orchestrator'):
                    orchestrator = app.state.orchestrator
                    logger.info("Using pre-warmed orchestrator for streaming")
            except:
                pass
            
            # Fallback: Initialize orchestrator if not pre-warmed
            if orchestrator is None:
                logger.info("Pre-warmed orchestrator not available, initializing new instance for streaming")
                llm_manager = get_llm_manager()
                llm_config = llm_manager.get_config("default")
                
                orchestrator = AgentOrchestrator(
                    llm_config=llm_config,
                    cache_service=cache_service
                )
                await orchestrator.initialize()

            
            # Create context - use session_id instead of conversation_id
            context = AgentContext(
                user_id=request.user_id or "anonymous",
                session_id=conversation_id,
                metadata={"source": "chat_stream"}
            )
            
            # Determine execution mode
            mode_map = {
                "single": ExecutionMode.SINGLE,
                "parallel": ExecutionMode.PARALLEL,
                "sequential": ExecutionMode.SEQUENTIAL
            }
            execution_mode = mode_map.get(request.mode, ExecutionMode.SINGLE)
            
            # Process message and stream response
            # Note: process_stream doesn't support execution mode, it auto-routes
            # Stream from orchestrator
            # We don't have a direct agent_type here if routed, 
            # but the orchestrator yields a "🤖 Routing to..." message first
            full_response = ""
            agent_used = "unknown" # Initialize agent_used for streaming
            async for chunk in orchestrator.process_stream(
                query=request.message,
                context=context,
                agent_type=None,
                attachments=request.attachments
            ):
                if chunk:
                    # If it's the routing message, we can extract agent_used for caching later
                    # but for now we'll just yield it
                    yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
                    
                    if "Routing to" in chunk:
                        import re
                        match = re.search(r"Routing to (.*)\.\.\.", chunk)
                        if match:
                            agent_used = match.group(1)
                    
                    full_response += chunk
                await asyncio.sleep(0.01)  # Small delay to prevent overwhelming the client
            
            # Send completion message
            yield f"data: {json.dumps({'type': 'done', 'message': full_response, 'conversation_id': conversation_id, 'agent_used': agent_used})}\n\n"
            
            # End trace (handle optional tracing)
            if trace_id:
                try:
                    await tracer.end_trace(
                        trace_id,
                        {"response_length": len(full_response)}
                    )
                except Exception as trace_error:
                    logger.warning(f"Failed to end trace: {trace_error}")
            
            logger.info(f"Streamed response for conversation {conversation_id}")
            
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            error_msg = json.dumps({'type': 'error', 'message': str(e)})
            yield f"data: {error_msg}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )



@router.get("/history/{conversation_id}")
async def get_conversation_history(conversation_id: str) -> Dict[str, Any]:
    """Get conversation history.

    Args:
        conversation_id: Conversation ID

    Returns:
        Conversation history with messages
    """
    try:
        cache_service = get_cache_service()
        cache_key = f"conversation:{conversation_id}"
        
        # Get conversation from cache (in production, get from database)
        conversation_data = await cache_service.get(cache_key)
        
        if conversation_data is None:
            logger.warning(f"Conversation not found: {conversation_id}")
            return {
                "conversation_id": conversation_id,
                "messages": [],
                "found": False
            }
        
        logger.info(f"Retrieved conversation history for {conversation_id}")
        
        return {
            "conversation_id": conversation_id,
            "messages": conversation_data,
            "found": True,
            "message_count": len(conversation_data)
        }
        
    except Exception as e:
        logger.error(f"Failed to get conversation history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation history"
        )


@router.delete("/history/{conversation_id}")
async def delete_conversation_history(conversation_id: str) -> Dict[str, str]:
    """Delete conversation history.

    Args:
        conversation_id: Conversation ID

    Returns:
        Deletion status
    """
    try:
        cache_service = get_cache_service()
        cache_key = f"conversation:{conversation_id}"
        
        await cache_service.delete(cache_key)
        
        logger.info(f"Deleted conversation {conversation_id}")
        
        return {
            "status": "deleted",
            "conversation_id": conversation_id
        }
        
    except Exception as e:
        logger.error(f"Failed to delete conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete conversation"
        )


# Conversation Management Endpoints

class ConversationCreate(BaseModel):
    """Create conversation request."""
    title: Optional[str] = "New Conversation"


class ConversationUpdate(BaseModel):
    """Update conversation request."""
    title: str


class ConversationResponse(BaseModel):
    """Conversation response model."""
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


@router.get("/conversations", response_model=List[ConversationResponse])
async def get_conversations(page: int = 1, limit: int = 20):
    """Get all conversations for the user.
    
    Args:
        page: Page number (1-indexed)
        limit: Number of conversations per page
        
    Returns:
        List of conversations
    """
    # TEMPORARILY DISABLED: Authentication removed
    # For now, return empty list since we don't have user context
    # In production, this would query the database for user's conversations
    logger.info(f"Getting conversations - page: {page}, limit: {limit}")
    return []


@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(request: ConversationCreate):
    """Create a new conversation.
    
    Args:
        request: Conversation creation request
        
    Returns:
        Created conversation
    """
    from datetime import datetime
    
    conversation_id = str(uuid4())
    now = datetime.utcnow().isoformat()
    
    logger.info(f"Creating conversation: {conversation_id} - {request.title}")
    
    return ConversationResponse(
        id=conversation_id,
        title=request.title or "New Conversation",
        created_at=now,
        updated_at=now,
        message_count=0
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(conversation_id: str):
    """Get a specific conversation.
    
    Args:
        conversation_id: Conversation ID
        
    Returns:
        Conversation details
        
    Raises:
        HTTPException: If conversation not found
    """
    from datetime import datetime
    
    # TEMPORARILY DISABLED: Authentication removed
    # For now, return a mock conversation
    # In production, this would query the database
    logger.info(f"Getting conversation: {conversation_id}")
    
    now = datetime.utcnow().isoformat()
    return ConversationResponse(
        id=conversation_id,
        title="Conversation",
        created_at=now,
        updated_at=now,
        message_count=0
    )


@router.patch("/conversations/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(conversation_id: str, request: ConversationUpdate):
    """Update conversation title.
    
    Args:
        conversation_id: Conversation ID
        request: Update request
        
    Returns:
        Updated conversation
    """
    from datetime import datetime
    
    logger.info(f"Updating conversation: {conversation_id} - {request.title}")
    
    now = datetime.utcnow().isoformat()
    return ConversationResponse(
        id=conversation_id,
        title=request.title,
        created_at=now,
        updated_at=now,
        message_count=0
    )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation.
    
    Args:
        conversation_id: Conversation ID
        
    Returns:
        Success message
    """
    logger.info(f"Deleting conversation: {conversation_id}")
    
    return {"message": "Conversation deleted successfully"}
