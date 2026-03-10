
import requests
import json

def test_chat():
    url = "http://localhost:8001/api/v1/chat/message"
    payload = {
        "message": "hi",
        "mode": "single"
    }
    try:
        response = requests.post(url, json=payload)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_chat()
