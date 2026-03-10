"""Quick test of SQL RAG agent after Gemini fix."""
import asyncio
from agents.sql_rag_agent import SQLRAGAgent

async def test():
    print("Testing SQL RAG Agent with Gemini...")
    print("=" * 60)
    
    try:
        agent = SQLRAGAgent()
        await agent.initialize()
        
        print(f"✅ SQL Agent initialized!")
        print(f"   Tables: {agent._get_table_names()}")
        
        # Test confidence
        query = "list all products"
        confidence = agent.can_handle(query, None)
        print(f"\n   Query: '{query}'")
        print(f"   Confidence: {confidence:.2f}")
        
        if confidence > 0.5:
            print(f"\n✅ SQL RAG agent will handle this query!")
        else:
            print(f"\n❌ Confidence too low, won't route to SQL RAG")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(test())
