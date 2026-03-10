"""
Comprehensive endpoint testing script for Technology Agentic RAG System.
Tests all API endpoints to ensure they work correctly before handover.
"""

import asyncio
import json
import requests
from typing import Dict, Any, List
from datetime import datetime

BASE_URL = "http://localhost:8000"
API_V1 = f"{BASE_URL}/api/v1"


class EndpointTester:
    """Test all backend endpoints."""
    
    def __init__(self):
        self.results: List[Dict[str, Any]] = []
        self.conversation_id = None
        
    def log_result(self, endpoint: str, method: str, status: str, details: str = ""):
        """Log test result."""
        result = {
            "timestamp": datetime.now().isoformat(),
            "endpoint": endpoint,
            "method": method,
            "status": status,
            "details": details
        }
        self.results.append(result)
        
        # Print result
        status_icon = "✅" if status == "PASS" else "❌"
        print(f"{status_icon} {method} {endpoint} - {status}")
        if details:
            print(f"   Details: {details}")
    
    def test_health(self):
        """Test health endpoint."""
        print("\n🔍 Testing Health Endpoint...")
        try:
            response = requests.get(f"{API_V1}/health", timeout=5)
            if response.status_code == 200:
                data = response.json()
                self.log_result("/health", "GET", "PASS", f"Service: {data.get('service')}")
            else:
                self.log_result("/health", "GET", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("/health", "GET", "FAIL", str(e))
    
    def test_get_conversations(self):
        """Test get all conversations."""
        print("\n🔍 Testing Get Conversations...")
        try:
            response = requests.get(f"{API_V1}/chat/conversations", timeout=5)
            if response.status_code == 200:
                data = response.json()
                self.log_result("/chat/conversations", "GET", "PASS", f"Count: {len(data)}")
            else:
                self.log_result("/chat/conversations", "GET", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("/chat/conversations", "GET", "FAIL", str(e))
    
    def test_create_conversation(self):
        """Test create conversation."""
        print("\n🔍 Testing Create Conversation...")
        try:
            payload = {"title": "Test Conversation"}
            response = requests.post(f"{API_V1}/chat/conversations", json=payload, timeout=5)
            if response.status_code == 200:
                data = response.json()
                self.conversation_id = data.get("id")
                self.log_result("/chat/conversations", "POST", "PASS", f"ID: {self.conversation_id}")
            else:
                self.log_result("/chat/conversations", "POST", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("/chat/conversations", "POST", "FAIL", str(e))
    
    def test_get_conversation(self):
        """Test get specific conversation."""
        if not self.conversation_id:
            print("\n⚠️  Skipping Get Conversation - No conversation ID")
            return
            
        print("\n🔍 Testing Get Specific Conversation...")
        try:
            response = requests.get(f"{API_V1}/chat/conversations/{self.conversation_id}", timeout=5)
            if response.status_code == 200:
                data = response.json()
                self.log_result(f"/chat/conversations/{self.conversation_id}", "GET", "PASS", f"Title: {data.get('title')}")
            else:
                self.log_result(f"/chat/conversations/{self.conversation_id}", "GET", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result(f"/chat/conversations/{self.conversation_id}", "GET", "FAIL", str(e))
    
    def test_update_conversation(self):
        """Test update conversation."""
        if not self.conversation_id:
            print("\n⚠️  Skipping Update Conversation - No conversation ID")
            return
            
        print("\n🔍 Testing Update Conversation...")
        try:
            payload = {"title": "Updated Test Conversation"}
            response = requests.patch(f"{API_V1}/chat/conversations/{self.conversation_id}", json=payload, timeout=5)
            if response.status_code == 200:
                data = response.json()
                self.log_result(f"/chat/conversations/{self.conversation_id}", "PATCH", "PASS", f"New Title: {data.get('title')}")
            else:
                self.log_result(f"/chat/conversations/{self.conversation_id}", "PATCH", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result(f"/chat/conversations/{self.conversation_id}", "PATCH", "FAIL", str(e))
    
    def test_chat_message(self):
        """Test non-streaming chat message."""
        print("\n🔍 Testing Chat Message (Non-Streaming)...")
        try:
            payload = {
                "message": "What is artificial intelligence?",
                "conversation_id": self.conversation_id,
                "mode": "single"
            }
            response = requests.post(f"{API_V1}/chat/message", json=payload, timeout=30)
            if response.status_code == 200:
                data = response.json()
                message_preview = data.get("message", "")[:50]
                self.log_result("/chat/message", "POST", "PASS", f"Response: {message_preview}...")
            else:
                self.log_result("/chat/message", "POST", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("/chat/message", "POST", "FAIL", str(e))
    
    def test_chat_stream(self):
        """Test streaming chat message."""
        print("\n🔍 Testing Chat Stream (SSE)...")
        try:
            payload = {
                "message": "Tell me about machine learning",
                "conversation_id": self.conversation_id,
                "mode": "single"
            }
            response = requests.post(
                f"{API_V1}/chat/stream",
                json=payload,
                stream=True,
                timeout=30
            )
            
            if response.status_code == 200:
                chunks_received = 0
                for line in response.iter_lines():
                    if line:
                        decoded = line.decode('utf-8')
                        if decoded.startswith('data: '):
                            chunks_received += 1
                            if chunks_received >= 3:  # Just verify we get some chunks
                                break
                
                if chunks_received > 0:
                    self.log_result("/chat/stream", "POST", "PASS", f"Chunks received: {chunks_received}")
                else:
                    self.log_result("/chat/stream", "POST", "FAIL", "No chunks received")
            else:
                self.log_result("/chat/stream", "POST", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("/chat/stream", "POST", "FAIL", str(e))
    
    def test_search(self):
        """Test search endpoint."""
        print("\n🔍 Testing Search Endpoint...")
        try:
            payload = {
                "query": "artificial intelligence",
                "limit": 5
            }
            response = requests.post(f"{API_V1}/search/", json=payload, timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.log_result("/search/", "POST", "PASS", f"Results: {len(data.get('results', []))}")
            else:
                self.log_result("/search/", "POST", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("/search/", "POST", "FAIL", str(e))
    
    def test_delete_conversation(self):
        """Test delete conversation."""
        if not self.conversation_id:
            print("\n⚠️  Skipping Delete Conversation - No conversation ID")
            return
            
        print("\n🔍 Testing Delete Conversation...")
        try:
            response = requests.delete(f"{API_V1}/chat/conversations/{self.conversation_id}", timeout=5)
            if response.status_code == 200:
                self.log_result(f"/chat/conversations/{self.conversation_id}", "DELETE", "PASS", "Deleted successfully")
            else:
                self.log_result(f"/chat/conversations/{self.conversation_id}", "DELETE", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result(f"/chat/conversations/{self.conversation_id}", "DELETE", "FAIL", str(e))
    
    def run_all_tests(self):
        """Run all endpoint tests."""
        print("=" * 60)
        print("🚀 Technology Agentic RAG System - Endpoint Testing")
        print("=" * 60)
        
        # Test in logical order
        self.test_health()
        self.test_get_conversations()
        self.test_create_conversation()
        self.test_get_conversation()
        self.test_update_conversation()
        self.test_chat_message()
        self.test_chat_stream()
        self.test_search()
        self.test_delete_conversation()
        
        # Print summary
        print("\n" + "=" * 60)
        print("📊 Test Summary")
        print("=" * 60)
        
        passed = sum(1 for r in self.results if r["status"] == "PASS")
        failed = sum(1 for r in self.results if r["status"] == "FAIL")
        total = len(self.results)
        
        print(f"Total Tests: {total}")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"Success Rate: {(passed/total*100):.1f}%")
        
        # Save results to file
        with open("test_results.json", "w") as f:
            json.dump(self.results, f, indent=2)
        print(f"\n📄 Detailed results saved to: test_results.json")
        
        return passed == total


if __name__ == "__main__":
    tester = EndpointTester()
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed! Backend is ready for handover.")
    else:
        print("\n⚠️  Some tests failed. Please review the results.")
