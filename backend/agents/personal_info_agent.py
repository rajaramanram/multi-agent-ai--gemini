"""Personal information RAG agent implementation (Tool 4).

This agent handles queries about user-specific data, personal documents,
and private information with appropriate access controls.
"""

import logging
from datetime import datetime
from typing import Any, AsyncGenerator, Dict, List, Optional

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from agents.base_agent import (
    AgentContext,
    AgentResponse,
    AgentStatus,
    RAGAgent,
)
from config.llm import LLMConfig, get_llm
from config.settings import settings
from services.cache_service import CacheService, get_cache_service
from services.vector_store import VectorStoreService, get_vector_store_service

logger = logging.getLogger(__name__)


# System prompt for personal info agent
PERSONAL_INFO_PROMPT = """You are a personal AI assistant with access to the user's private information and documents.
Your role is to help the user find and understand their personal data.

IMPORTANT GUIDELINES:
1. Only access and discuss information that belongs to the authenticated user
2. Never share or reference other users' personal information
3. Be helpful but respect privacy - don't make assumptions beyond the data
4. When information is not found, clearly state that
5. Provide sources/citations when referencing specific documents
6. Handle sensitive information (financial, health, etc.) with appropriate care

User Information:
- User ID: {user_id}
- Session: {session_id}

When answering:
1. Reference specific documents or data sources
2. Be accurate and don't hallucinate information
3. Indicate confidence level if information is incomplete
4. Suggest related documents the user might want to check

Current Query: {query}
"""


class PersonalInfoAgent(RAGAgent):
    """Personal information RAG agent.

    This is Tool 4: Personal Information RAG Agent for user-specific data.
    
    Features:
    - User-scoped document retrieval
    - Personal data access controls
    - Document citation
    - Privacy-aware responses
    - Multiple document type support
    """

    # Supported personal data categories
    DATA_CATEGORIES = [
        "documents",      # General documents
        "notes",          # Personal notes
        "emails",         # Email archives
        "calendar",       # Calendar events
        "contacts",       # Contact information
        "files",          # Uploaded files
        "preferences",    # User preferences
        "history",        # Activity history
    ]

    def __init__(
        self,
        vector_store: Optional[VectorStoreService] = None,
        llm_config: Optional[LLMConfig] = None,
        cache_service: Optional[CacheService] = None,
        enable_cache: bool = True,
        cache_ttl: int = 1800,
        collection_prefix: str = "personal_",
        top_k: int = 10,
        score_threshold: float = 0.4,
        **kwargs
    ):
        """Initialize the Personal Info agent.
        
        Args:
            vector_store: Vector store service
            llm_config: LLM configuration
            cache_service: Cache service
            enable_cache: Whether to cache responses
            cache_ttl: Cache TTL in seconds
            collection_prefix: Prefix for user collections
            top_k: Number of documents to retrieve
            score_threshold: Minimum similarity score
            **kwargs: Additional BaseAgent arguments
        """
        super().__init__(
            name="Personal Info Agent",
            description="Agent for managing and querying personal user information with RAG",
            vector_store=vector_store,
            top_k=top_k,
            score_threshold=score_threshold,
            **kwargs
        )
        
        self.llm_config = llm_config or LLMConfig()
        self.cache_service = cache_service
        self.enable_cache = enable_cache
        self.cache_ttl = cache_ttl
        self.collection_prefix = collection_prefix
        
        self._llm = None

    async def initialize(self) -> None:
        """Initialize agent resources."""
        await super().initialize()
        
        # Initialize services
        if self.vector_store is None:
            self.vector_store = get_vector_store_service()
        
        if self.cache_service is None and self.enable_cache:
            self.cache_service = get_cache_service()
        
        # Initialize LLM
        self._llm = self.llm_config.get_llm()
        
        self._logger.info("Personal Info agent initialized")

    def _get_user_collection(self, user_id: str, category: str = "documents") -> str:
        """Get collection name for user's data.
        
        Args:
            user_id: User identifier
            category: Data category
            
        Returns:
            Collection name
        """
        return f"{self.collection_prefix}{user_id}_{category}"

    async def _retrieve_personal_context(
        self,
        query: str,
        user_id: str,
        categories: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant personal documents.
        
        Args:
            query: Search query
            user_id: User identifier
            categories: Data categories to search
            
        Returns:
            List of relevant documents
        """
        categories = categories or ["documents"]
        all_results = []
        
        for category in categories:
            collection_name = self._get_user_collection(user_id, category)
            
            try:
                # Check if collection exists
                if not await self.vector_store.collection_exists(collection_name):
                    continue
                
                # Search in user's collection
                results = await self.vector_store.search(
                    query=query,
                    collection_name=collection_name,
                    limit=self.top_k,
                    filters={"user_id": user_id},
                    score_threshold=self.score_threshold
                )
                
                # Add category information
                for result in results:
                    result["category"] = category
                
                all_results.extend(results)
                
            except Exception as e:
                self._logger.warning(f"Error searching {category} for user {user_id}: {e}")
        
        # Sort by score and limit
        all_results.sort(key=lambda x: x.get("score", 0), reverse=True)
        return all_results[:self.top_k]

    async def _process_impl(
        self,
        query: str,
        context: AgentContext
    ) -> AgentResponse:
        """Process query about personal information.

        Args:
            query: Input query string
            context: Agent context with user info

        Returns:
            AgentResponse with results
        """
        user_id = context.user_id
        
        if not user_id:
            return AgentResponse(
                agent_name=self.name,
                query=query,
                response="I need to know who you are to access personal information. Please authenticate first.",
                status=AgentStatus.ERROR,
                error="User ID not provided"
            )
        
        # Check cache
        cache_key = f"personal:{user_id}:{hash(query)}"
        if self.enable_cache and self.cache_service:
            cached = await self.cache_service.get(cache_key)
            if cached:
                self._logger.info("Returning cached personal info response")
                return AgentResponse(
                    agent_name=self.name,
                    query=query,
                    response=cached["response"],
                    status=AgentStatus.SUCCESS,
                    sources=cached.get("sources", []),
                    citations=cached.get("citations", []),
                    metadata={"cached": True}
                )
        
        # Determine which categories to search
        categories = self._detect_categories(query)
        
        # Retrieve personal documents
        documents = await self._retrieve_personal_context(
            query=query,
            user_id=user_id,
            categories=categories
        )
        
        # Format context from documents
        formatted_context = self.format_context(documents)
        
        # Build citations
        citations = self._build_citations(documents)
        
        # Generate response
        response_text = await self._generate_response(
            query=query,
            context=formatted_context,
            user_id=user_id,
            session_id=context.session_id
        )
        
        # Generate follow-up questions
        follow_ups = await self._generate_followups(query, response_text, categories)
        
        response = AgentResponse(
            agent_name=self.name,
            query=query,
            response=response_text,
            status=AgentStatus.SUCCESS,
            sources=[
                {
                    "id": doc.get("id"),
                    "text": doc.get("text", "")[:200],
                    "category": doc.get("category"),
                    "score": doc.get("score")
                }
                for doc in documents
            ],
            citations=citations,
            follow_up_questions=follow_ups,
            metadata={
                "documents_found": len(documents),
                "categories_searched": categories
            }
        )
        
        # Cache response
        if self.enable_cache and self.cache_service:
            await self.cache_service.set(
                cache_key,
                {
                    "response": response_text,
                    "sources": response.sources,
                    "citations": citations
                },
                ttl=self.cache_ttl
            )
        
        return response

    def _detect_categories(self, query: str) -> List[str]:
        """Detect which data categories are relevant.
        
        Args:
            query: User query
            
        Returns:
            List of relevant categories
        """
        query_lower = query.lower()
        categories = []
        
        category_keywords = {
            "documents": ["document", "file", "pdf", "report", "paper"],
            "notes": ["note", "memo", "reminder", "jot"],
            "emails": ["email", "mail", "message", "inbox", "sent"],
            "calendar": ["calendar", "meeting", "event", "schedule", "appointment"],
            "contacts": ["contact", "person", "phone", "address", "colleague"],
            "preferences": ["preference", "setting", "option", "config"],
            "history": ["history", "past", "previous", "last time", "before"],
        }
        
        for category, keywords in category_keywords.items():
            if any(kw in query_lower for kw in keywords):
                categories.append(category)
        
        # Default to documents if nothing detected
        if not categories:
            categories = ["documents"]
        
        return categories

    def _build_citations(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Build citation list from documents.
        
        Args:
            documents: Retrieved documents
            
        Returns:
            List of citations
        """
        citations = []
        
        for i, doc in enumerate(documents, 1):
            metadata = doc.get("metadata", {})
            citation = {
                "index": i,
                "id": doc.get("id"),
                "title": metadata.get("title", f"Document {i}"),
                "source": metadata.get("source", "Personal Documents"),
                "category": doc.get("category", "documents"),
                "date": metadata.get("date", metadata.get("created_at")),
                "relevance_score": doc.get("score", 0)
            }
            citations.append(citation)
        
        return citations

    async def _generate_response(
        self,
        query: str,
        context: str,
        user_id: str,
        session_id: Optional[str] = None
    ) -> str:
        """Generate response using LLM.
        
        Args:
            query: User query
            context: Retrieved context
            user_id: User identifier
            session_id: Session identifier
            
        Returns:
            Generated response
        """
        if not context:
            return (
                "I couldn't find any personal documents related to your query. "
                "You might want to:\n"
                "1. Upload relevant documents to your personal storage\n"
                "2. Try rephrasing your question\n"
                "3. Check if the information exists in a different category"
            )
        
        system_prompt = PERSONAL_INFO_PROMPT.format(
            user_id=user_id,
            session_id=session_id or "N/A",
            query=query
        )
        
        user_prompt = f"""Based on the following personal documents, please answer my question.

RETRIEVED DOCUMENTS:
{context}

QUESTION: {query}

Please provide a helpful, accurate answer based only on the information found in my documents. 
Include specific references to sources when applicable."""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = await self._llm.ainvoke(messages)
        return response.content

    async def _generate_followups(
        self,
        query: str,
        response: str,
        categories: List[str]
    ) -> List[str]:
        """Generate follow-up question suggestions.
        
        Args:
            query: Original query
            response: Generated response
            categories: Searched categories
            
        Returns:
            List of follow-up questions
        """
        try:
            prompt = f"""Based on this conversation about personal information:
            
Question: {query}
Answer: {response[:500]}

Generate 3 brief, relevant follow-up questions the user might want to ask.
Return only the questions, one per line."""
            
            messages = [HumanMessage(content=prompt)]
            result = await self._llm.ainvoke(messages)
            
            questions = [
                q.strip().lstrip("0123456789.-) ")
                for q in result.content.split("\n")
                if q.strip()
            ][:3]
            
            return questions
            
        except Exception as e:
            self._logger.warning(f"Failed to generate follow-ups: {e}")
            return []

    async def add_personal_document(
        self,
        user_id: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
        category: str = "documents"
    ) -> str:
        """Add a document to user's personal collection.
        
        Args:
            user_id: User identifier
            text: Document text
            metadata: Document metadata
            category: Data category
            
        Returns:
            Document ID
        """
        collection_name = self._get_user_collection(user_id, category)
        
        # Ensure collection exists
        await self.vector_store.ensure_collection(collection_name)
        
        # Prepare document
        doc_metadata = {
            "user_id": user_id,
            "category": category,
            "created_at": datetime.utcnow().isoformat(),
            **(metadata or {})
        }
        
        documents = [{
            "text": text,
            "metadata": doc_metadata
        }]
        
        ids = await self.vector_store.add_documents(
            documents=documents,
            collection_name=collection_name
        )
        
        return ids[0] if ids else None

    async def delete_personal_document(
        self,
        user_id: str,
        document_id: str,
        category: str = "documents"
    ) -> bool:
        """Delete a document from user's collection.
        
        Args:
            user_id: User identifier
            document_id: Document ID
            category: Data category
            
        Returns:
            True if successful
        """
        collection_name = self._get_user_collection(user_id, category)
        
        return await self.vector_store.delete_documents(
            document_ids=[document_id],
            collection_name=collection_name
        )

    async def get_user_documents(
        self,
        user_id: str,
        category: str = "documents",
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List user's documents in a category.
        
        Args:
            user_id: User identifier
            category: Data category
            limit: Maximum documents to return
            
        Returns:
            List of document summaries
        """
        collection_name = self._get_user_collection(user_id, category)
        
        # Search with empty query to get all
        # This is a workaround - ideally we'd have a list method
        try:
            results = await self.vector_store.search(
                query="",
                collection_name=collection_name,
                limit=limit,
                filters={"user_id": user_id}
            )
            return results
        except Exception:
            return []

    def can_handle(self, query: str, context: Optional[AgentContext] = None) -> float:
        """Determine confidence for handling query.
        
        Args:
            query: Input query
            context: Optional context
            
        Returns:
            Confidence score 0.0-1.0
        """
        # Must have user context to handle personal queries
        if context is None or not context.user_id:
            return 0.0
        
        confidence = 0.3
        query_lower = query.lower()
        
        # Strong personal indicators
        personal_keywords = ["my", "mine", "personal", "private", "i have", 
                           "i saved", "i uploaded", "i wrote", "i created"]
        if any(kw in query_lower for kw in personal_keywords):
            confidence += 0.5
        
        # Category-specific keywords
        if any(cat in query_lower for cat in self.DATA_CATEGORIES):
            confidence += 0.2
        
        # Questions about past actions
        past_keywords = ["did i", "have i", "when did i", "what did i"]
        if any(kw in query_lower for kw in past_keywords):
            confidence += 0.3
        
        return min(max(confidence, 0.0), 1.0)

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        self._llm = None
        await super().cleanup()
