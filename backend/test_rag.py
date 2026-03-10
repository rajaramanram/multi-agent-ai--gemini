
import requests
import time
import os

API_URL = "http://localhost:8001/api/v1"

def test_rag_flow():
    # 1. Create a dummy PDF file
    from reportlab.pdfgen import canvas
    filename = "test_rag_doc.pdf"
    c = canvas.Canvas(filename)
    c.drawString(100, 750, "The secret code for the project is ALPHA-OMEGA-99.")
    c.save()
    
    print(f"Created {filename}")

    try:
        # 2. Upload File
        print("Uploading file...")
        with open(filename, 'rb') as f:
            files = {'file': (filename, f, 'application/pdf')}
            response = requests.post(f"{API_URL}/upload/", files=files)
        
        response.raise_for_status()
        file_id = response.json()['id']
        print(f"File uploaded. ID: {file_id}")
        
        # 3. Wait for background processing (give it 5 seconds)
        print("Waiting for background ingestion...")
        time.sleep(5)
        
        # 4. Query Chat
        print(f"Querying chat with attachment {file_id}...")
        query = "What is the secret code mentioned in the uploaded document?"
        
        payload = {
            "message": query,
            "model_provider": "google",
            "model_name": "gemini-2.5-flash",
            "attachments": [
                {"id": file_id, "filename": filename, "type": "application/pdf"}
            ],
            "stream": False 
        }
        
        # Non-streaming first to see full response object if needed, or stream
        # Let's stick to non-streaming for simpler debugging of the response logic
        response = requests.post(f"{API_URL}/chat/message", json=payload)
        response.raise_for_status()
        data = response.json()
        full_response = data.get("message", "")
        
        print(f"Agent Response: {full_response}")
            
        if "ALPHA-OMEGA-99" in full_response:
            print("SUCCESS: Retrieved secret code from document!")
        else:
            print("FAILURE: Did not find secret code in response.")
            
    except Exception as e:
        print(f"Test failed: {e}")
    finally:
        if os.path.exists(filename):
            os.remove(filename)

if __name__ == "__main__":
    test_rag_flow()
