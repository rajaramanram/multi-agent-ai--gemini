"""Test upload and indexing flow."""
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from services.document_processor import get_document_processor

async def test_upload():
    """Test document upload and indexing."""
    processor = get_document_processor()
    
    # Process the test Flask document
    test_file = "uploads/test_flask.txt"
    
    if not os.path.exists(test_file):
        print(f"❌ Test file not found: {test_file}")
        return
    
    print(f"Processing {test_file}...")
    try:
        document_ids = await processor.process_file(
            test_file,
            metadata={"original_filename": "test_flask.txt"},
            collection_name="knowledge_base"
        )
        print(f"✅ Successfully indexed {len(document_ids)} chunks!")
        print(f"Document IDs: {document_ids[:3]}...")  # Show first 3
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_upload())
