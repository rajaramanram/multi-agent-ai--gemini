"""LLM configuration and client factory."""

import logging
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, AsyncGenerator, Dict, List, Optional, Union

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import settings

logger = logging.getLogger(__name__)


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    GOOGLE = "google"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class LLMConfig:
    """LLM configuration and factory.
    
    Provides unified interface for different LLM providers
    with streaming support and configuration management.
    """

    _instances: Dict[str, BaseChatModel] = {}

    def __init__(
        self,
        provider: str = "google",
        model: str = "gemini-2.5-flash",
        api_key: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        top_p: float = 0.95,
        streaming: bool = True
    ):
        """Initialize LLM config.

        Args:
            provider: LLM provider (google, openai, anthropic)
            model: Model name
            api_key: API key (uses settings if not provided)
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            top_p: Nucleus sampling parameter
            streaming: Enable streaming responses
        """
        self.provider = LLMProvider(provider.lower())
        self.model = model
        self.api_key = api_key or settings.llm_api_key
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.top_p = top_p
        self.streaming = streaming
        
        # Initialize LLM client
        self._llm: Optional[BaseChatModel] = None

    def _get_cache_key(self) -> str:
        """Generate cache key for LLM instance."""
        return f"{self.provider.value}:{self.model}:{self.temperature}"

    def get_llm(self) -> BaseChatModel:
        """Get LangChain LLM instance.
        
        Returns:
            LangChain chat model
        """
        cache_key = self._get_cache_key()
        
        if cache_key not in LLMConfig._instances:
            LLMConfig._instances[cache_key] = self._create_llm()
        
        return LLMConfig._instances[cache_key]

    def _create_llm(self) -> BaseChatModel:
        """Create LLM instance based on provider.
        
        Returns:
            LangChain chat model
        """
        if self.provider == LLMProvider.GOOGLE:
            return self._create_google_llm()
        elif self.provider == LLMProvider.OPENAI:
            return self._create_openai_llm()
        elif self.provider == LLMProvider.ANTHROPIC:
            return self._create_anthropic_llm()
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    def _create_google_llm(self) -> ChatGoogleGenerativeAI:
        """Create Google Gemini LLM.
        
        Returns:
            ChatGoogleGenerativeAI instance
        """
        return ChatGoogleGenerativeAI(
            model=self.model,
            google_api_key=self.api_key,
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
            top_p=self.top_p,
            convert_system_message_to_human=True
        )

    def _create_openai_llm(self) -> BaseChatModel:
        """Create OpenAI LLM.
        
        Returns:
            ChatOpenAI instance
        """
        try:
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=self.model,
                api_key=self.api_key,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                streaming=self.streaming
            )
        except ImportError:
            raise ImportError("langchain-openai not installed. Run: pip install langchain-openai")

    def _create_anthropic_llm(self) -> BaseChatModel:
        """Create Anthropic Claude LLM.
        
        Returns:
            ChatAnthropic instance
        """
        try:
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=self.model,
                api_key=self.api_key,
                temperature=self.temperature,
                max_tokens=self.max_tokens or 4096
            )
        except ImportError:
            raise ImportError("langchain-anthropic not installed. Run: pip install langchain-anthropic")

    async def generate(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """Generate response from messages.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            **kwargs: Additional generation parameters
            
        Returns:
            Generated text response
        """
        llm = self.get_llm()
        langchain_messages = self._convert_messages(messages)
        
        response = await llm.ainvoke(langchain_messages, **kwargs)
        return response.content

    async def generate_stream(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Generate streaming response.
        
        Args:
            messages: List of message dicts
            **kwargs: Additional generation parameters
            
        Yields:
            Response chunks
        """
        llm = self.get_llm()
        langchain_messages = self._convert_messages(messages)
        
        async for chunk in llm.astream(langchain_messages, **kwargs):
            if hasattr(chunk, "content") and chunk.content:
                yield chunk.content

    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[BaseMessage]:
        """Convert dict messages to LangChain format.
        
        Args:
            messages: List of message dicts
            
        Returns:
            List of LangChain message objects
        """
        langchain_messages = []
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                langchain_messages.append(SystemMessage(content=content))
            elif role == "assistant":
                langchain_messages.append(AIMessage(content=content))
            else:
                langchain_messages.append(HumanMessage(content=content))
        
        return langchain_messages

    async def count_tokens(self, text: str) -> int:
        """Estimate token count for text.
        
        Args:
            text: Input text
            
        Returns:
            Estimated token count
        """
        # Rough estimation: ~4 chars per token for English
        return len(text) // 4


class LLMManager:
    """Manager for multiple LLM configurations.
    
    Provides access to different LLMs for different use cases
    (e.g., fast model for routing, powerful model for generation).
    """
    
    def __init__(self):
        """Initialize LLM manager with default configurations."""
        self._configs: Dict[str, LLMConfig] = {}
        
        # Default configurations
        self._configs["default"] = LLMConfig(
            provider=settings.llm_provider,
            model=settings.llm_model,
            api_key=settings.llm_api_key
        )
        
        self._configs["fast"] = LLMConfig(
            provider=settings.llm_provider,
            model="gemini-1.5-flash" if settings.llm_provider == "google" else settings.llm_model,
            api_key=settings.llm_api_key,
            temperature=0.3
        )
        
        self._configs["creative"] = LLMConfig(
            provider=settings.llm_provider,
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            temperature=0.9
        )

    def get_config(self, name: str = "default") -> LLMConfig:
        """Get LLM configuration by name.
        
        Args:
            name: Configuration name
            
        Returns:
            LLMConfig instance
        """
        if name not in self._configs:
            logger.warning(f"LLM config '{name}' not found, using default")
            return self._configs["default"]
        return self._configs[name]

    def get_llm(self, name: str = "default") -> BaseChatModel:
        """Get LLM instance by config name.
        
        Args:
            name: Configuration name
            
        Returns:
            LangChain chat model
        """
        return self.get_config(name).get_llm()

    def register_config(self, name: str, config: LLMConfig) -> None:
        """Register a new LLM configuration.
        
        Args:
            name: Configuration name
            config: LLMConfig instance
        """
        self._configs[name] = config


# Global LLM manager instance
_llm_manager: Optional[LLMManager] = None


def get_llm_manager() -> LLMManager:
    """Get global LLM manager instance.
    
    Returns:
        LLMManager instance
    """
    global _llm_manager
    if _llm_manager is None:
        _llm_manager = LLMManager()
    return _llm_manager


def get_llm(config_name: str = "default") -> BaseChatModel:
    """Get LLM instance by config name.
    
    Args:
        config_name: Configuration name
        
    Returns:
        LangChain chat model
    """
    return get_llm_manager().get_llm(config_name)
