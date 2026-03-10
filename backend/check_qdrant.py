"""Simple test to check Qdrant collection."""
from qdrant_client import QdrantClient
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize client
client = QdrantClient(
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY"),
    timeout=30.0
)

# Get collection info
try:
    info = client.get_collection("knowledge_base")
    print(f"Collection: knowledge_base")
    print(f"Points count: {info.points_count}")
    print(f"Vectors count: {info.vectors_count}")
    print(f"Status: {info.status}")
    
    # Try to scroll through some points
    if info.points_count > 0:
        print("\nSample points:")
        scroll_result = client.scroll(
            collection_name="knowledge_base",
            limit=3,
            with_payload=True,
            with_vectors=False
        )
        for point in scroll_result[0]:
            print(f"\nPoint ID: {point.id}")
            print(f"Source: {point.payload.get('source', 'Unknown')}")
            print(f"Text preview: {point.payload.get('text', '')[:150]}...")
    else:
        print("\n⚠️  Collection is EMPTY - no documents indexed!")
        
except Exception as e:
    print(f"Error: {e}")
