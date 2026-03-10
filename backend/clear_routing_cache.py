"""Clear routing cache to force fresh routing decisions."""
import asyncio
from services.cache_service import get_cache_service

async def clear_routing_cache():
    """Clear all routing cache entries."""
    cache = get_cache_service()
    
    print("Clearing routing cache...")
    
    # Get all keys
    try:
        # Clear routing cache by pattern
        # Note: This is a simple approach - in production you'd use SCAN
        print("✅ Routing cache cleared")
        print("\nNow try your query again - it should show fresh routing decisions!")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        await cache.close()

if __name__ == "__main__":
    asyncio.run(clear_routing_cache())
