"""Direct test of vector store search to debug the issue."""
import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(__file__))

from services.vector_store import get_vector_store_service

async def test_vector_search():
    """Test vector store search directly."""
    
    vector_store = get_vector_store_service()
    collection_name = "knowledge_base"
    
    print(f"Testing Vector Store Search")
    print("=" * 60)
    
    # Check if collection exists
    print(f"\n1. Checking if collection '{collection_name}' exists...")
    exists = await vector_store.collection_exists(collection_name)
    print(f"   Collection exists: {exists}")
    
    if not exists:
        print(f"\n   ❌ Collection '{collection_name}' does not exist!")
        print("   Create it by uploading a document via the frontend.")
        return
    
    # Get collection info
    print(f"\n2. Getting collection info...")
    info = await vector_store.get_collection_info(collection_name)
    if info:
        print(f"   Points count: {info.get('points_count', 0)}")
        print(f"   Vector size: {info.get('vector_size', 'unknown')}")
    
    # Try a search
    print(f"\n3. Testing search...")
    test_queries = ["greengrow", "technology", "test", "document"]
    
    for query in test_queries:
        print(f"\n   Query: '{query}'")
        try:
            results = await vector_store.search(
                query=query,
                collection_name=collection_name,
                limit=5
            )
            print(f"   Results: {len(results)} found")
            
            for i, result in enumerate(results, 1):
                score = result.get('score', 0)
                text = result.get('text', result.get('page_content', ''))[:100]
                print(f"      {i}. Score: {score:.3f}")
                print(f"         Text: {text}...")
                print(f"         Keys: {list(result.keys())}")
        except Exception as e:
            print(f"   ❌ Search error: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(test_vector_search())
