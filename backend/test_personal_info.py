"""Test script to add personal documents and verify personal_info agent."""
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from agents.personal_info_agent import PersonalInfoAgent
from services.vector_store import get_vector_store_service

async def test_personal_info():
    """Test personal info agent with sample data."""
    
    # Initialize agent
    agent = PersonalInfoAgent()
    await agent.initialize()
    
    # Test user ID
    test_user_id = "test_user_123"
    
    print(f"Testing Personal Info Agent for user: {test_user_id}")
    print("=" * 60)
    
    # Add some test personal documents
    print("\n1. Adding test personal documents...")
    
    # Document 1: Resume
    resume_text = """
John Doe
Software Engineer

Contact:
Email: john.doe@example.com
Phone: (555) 123-4567
Location: San Francisco, CA

Experience:
- Senior Software Engineer at TechCorp (2020-Present)
  - Led development of microservices architecture
  - Managed team of 5 engineers
  - Technologies: Python, FastAPI, Docker, Kubernetes

- Software Engineer at StartupXYZ (2018-2020)
  - Built RESTful APIs and data pipelines
  - Technologies: Node.js, MongoDB, AWS

Education:
- BS in Computer Science, Stanford University (2018)

Skills:
- Languages: Python, JavaScript, TypeScript, Go
- Frameworks: FastAPI, React, Next.js
- Cloud: AWS, GCP, Azure
- Databases: PostgreSQL, MongoDB, Redis
"""
    
    doc1_id = await agent.add_personal_document(
        user_id=test_user_id,
        text=resume_text,
        metadata={"type": "resume", "title": "John Doe Resume"},
        category="documents"
    )
    print(f"   ✅ Added resume: {doc1_id}")
    
    # Document 2: Personal notes
    notes_text = """
Personal Project Ideas:
1. AI-powered task manager with natural language processing
2. Personal finance tracker with ML-based spending predictions
3. Recipe recommendation system based on dietary preferences

Learning Goals for 2026:
- Master Rust programming language
- Deep dive into distributed systems
- Learn advanced machine learning techniques
- Contribute to open source projects

Books to Read:
- Designing Data-Intensive Applications
- The Pragmatic Programmer
- Clean Architecture
"""
    
    doc2_id = await agent.add_personal_document(
        user_id=test_user_id,
        text=notes_text,
        metadata={"type": "notes", "title": "Personal Notes"},
        category="documents"
    )
    print(f"   ✅ Added notes: {doc2_id}")
    
    # Document 3: Health info
    health_text = """
Health Information:
Blood Type: O+
Allergies: Penicillin, Peanuts
Height: 5'10"
Weight: 175 lbs

Medical History:
- Appendectomy (2015)
- Broken arm (2010)

Current Medications:
- Daily multivitamin
- Vitamin D supplement

Exercise Routine:
- Running 3x per week (5K)
- Gym workouts 2x per week
- Yoga on weekends

Dietary Preferences:
- Vegetarian
- Gluten-free
"""
    
    doc3_id = await agent.add_personal_document(
        user_id=test_user_id,
        text=health_text,
        metadata={"type": "health", "title": "Health Information"},
        category="documents"
    )
    print(f"   ✅ Added health info: {doc3_id}")
    
    # Verify collection exists
    print("\n2. Verifying collection...")
    vector_store = get_vector_store_service()
    collection_name = f"personal_{test_user_id}_documents"
    
    info = await vector_store.get_collection_info(collection_name)
    if info:
        print(f"   ✅ Collection '{collection_name}' exists")
        print(f"   📊 Points count: {info.get('points_count', 0)}")
    else:
        print(f"   ❌ Collection '{collection_name}' not found!")
    
    # Test queries
    print("\n3. Testing queries...")
    
    test_queries = [
        "What is my work experience?",
        "What are my learning goals?",
        "What are my allergies?",
        "Tell me about my skills"
    ]
    
    from agents.base_agent import AgentContext
    
    for query in test_queries:
        print(f"\n   Query: '{query}'")
        context = AgentContext(
            user_id=test_user_id,
            session_id="test_session"
        )
        
        response = await agent.process(query, context)
        print(f"   Response: {response.response[:200]}...")
        print(f"   Status: {response.status}")
        print(f"   Sources: {len(response.sources)} found")
    
    print("\n" + "=" * 60)
    print("✅ Personal Info Agent test complete!")

if __name__ == "__main__":
    asyncio.run(test_personal_info())
