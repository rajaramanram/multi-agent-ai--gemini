"""Direct test of SQL RAG agent routing and execution."""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from agents.sql_rag_agent import SQLRAGAgent
from agents.langchain_agent import LangChainAgent
from models.agent import AgentContext

async def test_sql_rag_routing():
    """Test SQL RAG agent can_handle method."""
    
    print("Testing SQL RAG Agent Routing")
    print("=" * 60)
    
    # Initialize agents
    sql_agent = SQLRAGAgent()
    langchain_agent = LangChainAgent()
    
    await sql_agent.initialize()
    await langchain_agent.initialize()
    
    # Test queries
    test_queries = [
        "list all products",
        "show me all users",
        "how many orders are there",
        "what is the weather",  # Should NOT trigger SQL
    ]
    
    for query in test_queries:
        print(f"\nQuery: '{query}'")
        print("-" * 60)
        
        sql_confidence = sql_agent.can_handle(query, None)
        langchain_confidence = langchain_agent.can_handle(query, None)
        
        print(f"  SQL RAG confidence:  {sql_confidence:.2f}")
        print(f"  LangChain confidence: {langchain_confidence:.2f}")
        
        if sql_confidence > langchain_confidence:
            print(f"  ✅ Would route to: SQL RAG")
        else:
            print(f"  ❌ Would route to: LangChain")
    
    # Test actual execution
    print("\n" + "=" * 60)
    print("Testing SQL RAG Execution")
    print("=" * 60)
    
    query = "list all products"
    print(f"\nExecuting: '{query}'")
    
    try:
        context = AgentContext(user_id="test", session_id="test")
        response = await sql_agent.execute(query, context)
        
        print(f"\n✅ Response:")
        print(response.response[:500])
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(test_sql_rag_routing())
