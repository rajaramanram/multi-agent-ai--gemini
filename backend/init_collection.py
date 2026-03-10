"""Initialize knowledge_base collection in Qdrant."""
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize client
client = QdrantClient(
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY"),
    timeout=30.0
)

# Create knowledge_base collection
try:
    client.create_collection(
        collection_name="knowledge_base",
        vectors_config=VectorParams(
            size=384,  # all-MiniLM-L6-v2 embedding dimension
            distance=Distance.COSINE
        )
    )
    print("✅ Created knowledge_base collection successfully!")
    
    # Verify
    info = client.get_collection("knowledge_base")
    print(f"Collection info: {info.points_count} points, status: {info.status}")
    
except Exception as e:
    if "already exists" in str(e):
        print("✅ Collection already exists")
    else:
        print(f"❌ Error: {e}")
