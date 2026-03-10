"""Simple script to add test personal documents directly to Qdrant."""
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams, PointStruct
import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

# Initialize
client = QdrantClient(
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY")
)

# Initialize embedding model
model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

# Test user
user_id = "test_user_123"
collection_name = f"personal_{user_id}_documents"

print(f"Creating collection: {collection_name}")

# Create collection
try:
    client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=384, distance=Distance.COSINE)
    )
    print("✅ Collection created")
except Exception as e:
    if "already exists" in str(e):
        print("✅ Collection already exists")
    else:
        print(f"❌ Error: {e}")
        exit(1)

# Test documents
documents = [
    {
        "text": "John Doe is a Senior Software Engineer at TechCorp with 5 years of experience. Skills include Python, FastAPI, Docker, and Kubernetes. Email: john.doe@example.com",
        "metadata": {"type": "resume", "user_id": user_id}
    },
    {
        "text": "Learning goals for 2026: Master Rust programming, deep dive into distributed systems, learn advanced ML techniques, contribute to open source",
        "metadata": {"type": "notes", "user_id": user_id}
    },
    {
        "text": "Health info: Blood type O+, Allergies to Penicillin and Peanuts, Vegetarian diet, Gluten-free preferences",
        "metadata": {"type": "health", "user_id": user_id}
    }
]

print(f"\nAdding {len(documents)} documents...")

points = []
for i, doc in enumerate(documents):
    # Generate embedding
    embedding = model.encode(doc["text"]).tolist()
    
    # Create point
    point = PointStruct(
        id=i,  # Use integer ID
        vector=embedding,
        payload={
            "text": doc["text"],
            "metadata": doc["metadata"],
            "user_id": user_id,
            **doc["metadata"]
        }
    )
    points.append(point)

# Upload
client.upsert(collection_name=collection_name, points=points)
print(f"✅ Added {len(points)} documents")

# Verify
info = client.get_collection(collection_name)
print(f"\n📊 Collection info:")
print(f"   Points: {info.points_count}")
print(f"   Status: {info.status}")

# Test search
print(f"\n🔍 Testing search...")
test_query = "What are my skills?"
query_vector = model.encode(test_query).tolist()

results = client.search(
    collection_name=collection_name,
    query_vector=query_vector,
    limit=3
)

print(f"   Query: '{test_query}'")
print(f"   Results: {len(results)}")
for i, result in enumerate(results, 1):
    print(f"   {i}. Score: {result.score:.3f}")
    print(f"      Text: {result.payload['text'][:100]}...")

print("\n✅ Test data setup complete!")
