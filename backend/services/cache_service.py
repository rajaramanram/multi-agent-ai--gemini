"""Caching service for Redis operations."""

import asyncio
import json
import logging
from datetime import timedelta
from typing import Any, Dict, List, Optional, Union

import redis.asyncio as redis
from redis.asyncio.connection import ConnectionPool

from config.settings import settings

logger = logging.getLogger(__name__)


class CacheService:
    """Async service for Redis caching operations.
    
    Provides thread-safe async caching with serialization support,
    TTL management, and common cache patterns.
    """

    _instance: Optional["CacheService"] = None
    _pool: Optional[ConnectionPool] = None

    def __init__(
        self, 
        redis_url: str,
        default_ttl: int = 3600,
        prefix: str = "agentic_rag:"
    ):
        """Initialize cache service.

        Args:
            redis_url: Redis connection URL
            default_ttl: Default TTL in seconds
            prefix: Key prefix for namespacing
        """
        self.redis_url = redis_url
        self.default_ttl = default_ttl
        self.prefix = prefix
        self._client: Optional[redis.Redis] = None
        self._lock = asyncio.Lock()

    @classmethod
    def get_instance(cls, **kwargs) -> "CacheService":
        """Get singleton instance.
        
        Returns:
            CacheService singleton instance
        """
        if cls._instance is None:
            cls._instance = cls(
                redis_url=kwargs.get("redis_url", settings.redis_url),
                **{k: v for k, v in kwargs.items() if k != "redis_url"}
            )
        return cls._instance

    async def _get_client(self) -> redis.Redis:
        """Get or create Redis client.
        
        Returns:
            Redis client instance
        """
        if self._client is None:
            async with self._lock:
                if self._client is None:
                    if CacheService._pool is None:
                        CacheService._pool = ConnectionPool.from_url(
                            self.redis_url,
                            max_connections=10,
                            decode_responses=True
                        )
                    self._client = redis.Redis(connection_pool=CacheService._pool)
        return self._client

    def _make_key(self, key: str) -> str:
        """Create prefixed cache key.
        
        Args:
            key: Raw key
            
        Returns:
            Prefixed key
        """
        return f"{self.prefix}{key}"

    def _serialize(self, value: Any) -> str:
        """Serialize value for storage.
        
        Args:
            value: Value to serialize
            
        Returns:
            JSON string
        """
        return json.dumps(value, default=str)

    def _deserialize(self, value: str) -> Any:
        """Deserialize stored value.
        
        Args:
            value: JSON string
            
        Returns:
            Deserialized value
        """
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        try:
            client = await self._get_client()
            value = await client.get(self._make_key(key))
            if value is not None:
                return self._deserialize(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds

        Returns:
            True if successful
        """
        try:
            client = await self._get_client()
            serialized = self._serialize(value)
            ttl = ttl or self.default_ttl
            
            await client.setex(
                self._make_key(key),
                timedelta(seconds=ttl),
                serialized
            )
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete value from cache.

        Args:
            key: Cache key

        Returns:
            True if successful
        """
        try:
            client = await self._get_client()
            await client.delete(self._make_key(key))
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """Check if key exists.
        
        Args:
            key: Cache key
            
        Returns:
            True if key exists
        """
        try:
            client = await self._get_client()
            return await client.exists(self._make_key(key)) > 0
        except Exception as e:
            logger.error(f"Cache exists error: {e}")
            return False

    async def get_or_set(
        self,
        key: str,
        factory: callable,
        ttl: Optional[int] = None
    ) -> Any:
        """Get from cache or compute and set.
        
        Args:
            key: Cache key
            factory: Async callable to compute value if not cached
            ttl: Time to live in seconds
            
        Returns:
            Cached or computed value
        """
        value = await self.get(key)
        if value is not None:
            return value
            
        # Compute value
        if asyncio.iscoroutinefunction(factory):
            value = await factory()
        else:
            value = factory()
            
        await self.set(key, value, ttl)
        return value

    async def mget(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple values.
        
        Args:
            keys: List of cache keys
            
        Returns:
            Dict of key-value pairs
        """
        try:
            client = await self._get_client()
            prefixed_keys = [self._make_key(k) for k in keys]
            values = await client.mget(prefixed_keys)
            
            result = {}
            for key, value in zip(keys, values):
                if value is not None:
                    result[key] = self._deserialize(value)
            return result
        except Exception as e:
            logger.error(f"Cache mget error: {e}")
            return {}

    async def mset(
        self,
        mapping: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Set multiple values.
        
        Args:
            mapping: Dict of key-value pairs
            ttl: Time to live in seconds
            
        Returns:
            True if successful
        """
        try:
            client = await self._get_client()
            ttl = ttl or self.default_ttl
            
            pipe = client.pipeline()
            for key, value in mapping.items():
                serialized = self._serialize(value)
                pipe.setex(
                    self._make_key(key),
                    timedelta(seconds=ttl),
                    serialized
                )
            await pipe.execute()
            return True
        except Exception as e:
            logger.error(f"Cache mset error: {e}")
            return False

    async def incr(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment counter.
        
        Args:
            key: Cache key
            amount: Increment amount
            
        Returns:
            New value or None
        """
        try:
            client = await self._get_client()
            return await client.incrby(self._make_key(key), amount)
        except Exception as e:
            logger.error(f"Cache incr error: {e}")
            return None

    async def expire(self, key: str, ttl: int) -> bool:
        """Set key expiration.
        
        Args:
            key: Cache key
            ttl: Time to live in seconds
            
        Returns:
            True if successful
        """
        try:
            client = await self._get_client()
            return await client.expire(self._make_key(key), ttl)
        except Exception as e:
            logger.error(f"Cache expire error: {e}")
            return False

    async def ttl(self, key: str) -> int:
        """Get remaining TTL.
        
        Args:
            key: Cache key
            
        Returns:
            TTL in seconds, -1 if no expire, -2 if not exists
        """
        try:
            client = await self._get_client()
            return await client.ttl(self._make_key(key))
        except Exception as e:
            logger.error(f"Cache ttl error: {e}")
            return -2

    async def clear_pattern(self, pattern: str) -> int:
        """Delete keys matching pattern.
        
        Args:
            pattern: Key pattern (e.g., "user:*")
            
        Returns:
            Number of deleted keys
        """
        try:
            client = await self._get_client()
            full_pattern = self._make_key(pattern)
            
            deleted = 0
            async for key in client.scan_iter(match=full_pattern):
                await client.delete(key)
                deleted += 1
            
            return deleted
        except Exception as e:
            logger.error(f"Cache clear pattern error: {e}")
            return 0

    async def clear(self) -> bool:
        """Clear all cache with prefix.

        Returns:
            True if successful
        """
        try:
            return await self.clear_pattern("*") >= 0
        except Exception as e:
            logger.error(f"Cache clear error: {e}")
            return False

    async def health_check(self) -> bool:
        """Check Redis connection health.
        
        Returns:
            True if healthy
        """
        try:
            client = await self._get_client()
            await client.ping()
            return True
        except Exception as e:
            logger.error(f"Cache health check failed: {e}")
            return False

    async def close(self) -> None:
        """Close Redis connection."""
        if self._client:
            await self._client.close()
            self._client = None


# Decorator for caching function results
def cached(
    key_template: str,
    ttl: Optional[int] = None
):
    """Decorator to cache function results.
    
    Args:
        key_template: Key template with {arg} placeholders
        ttl: Cache TTL in seconds
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            cache = CacheService.get_instance()
            
            # Build cache key from template
            key = key_template.format(*args, **kwargs)
            
            # Try cache first
            cached_value = await cache.get(key)
            if cached_value is not None:
                return cached_value
            
            # Compute and cache
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            
            await cache.set(key, result, ttl)
            return result
        return wrapper
    return decorator


# Factory function for dependency injection
def get_cache_service() -> CacheService:
    """Get cache service instance.
    
    Returns:
        CacheService instance
    """
    return CacheService.get_instance()
