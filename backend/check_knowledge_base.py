"""Check what documents are in the knowledge_base collection."""
from qdrant_client import QdrantClient
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize
client = QdrantClient(
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY")
)

collection_name = "knowledge_base"

print(f"Checking collection: {collection_name}")
print("=" * 60)

try:
    # Get collection info
    info = client.get_collection(collection_name)
    print(f"\n📊 Collection Info:")
    print(f"   Points count: {info.points_count}")
    print(f"   Status: {info.status}")
    print(f"   Vector size: {info.config.params.vectors.size}")
    
    if info.points_count > 0:
        print(f"\n📄 Scrolling through documents...")
        
        # Scroll through all points
        offset = None
        all_points = []
        
        while True:
            result = client.scroll(
                collection_name=collection_name,
                limit=10,
                offset=offset,
                with_payload=True,
                with_vectors=False
            )
            
            points, next_offset = result
            all_points.extend(points)
            
            if next_offset is None:
                break
            offset = next_offset
        
        print(f"\n   Total documents retrieved: {len(all_points)}")
        
        # Display each document
        for i, point in enumerate(all_points, 1):
            print(f"\n   Document {i}:")
            print(f"   ID: {point.id}")
            
            payload = point.payload or {}
            
            # Show text content
            if 'text' in payload:
                text = payload['text']
                print(f"   Text: {text[:200]}..." if len(text) > 200 else f"   Text: {text}")
            
            if 'page_content' in payload:
                content = payload['page_content']
                print(f"   Content: {content[:200]}..." if len(content) > 200 else f"   Content: {content}")
            
            # Show metadata
            if 'metadata' in payload:
                print(f"   Metadata: {payload['metadata']}")
            
            # Show source
            if 'source' in payload:
                print(f"   Source: {payload['source']}")
            
            print(f"   All keys: {list(payload.keys())}")
    else:
        print("\n⚠️  Collection is empty! No documents found.")
        print("\nTo add documents:")
        print("1. Upload a file via the frontend")
        print("2. Or run: python test_upload_flow.py")
        
except Exception as e:
    print(f"\n❌ Error: {e}")
    print(f"\nCollection '{collection_name}' might not exist.")
    print("Create it by uploading a document via the frontend.")

print("\n" + "=" * 60)
