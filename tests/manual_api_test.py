import requests
import json
import time

BASE_URL = "http://localhost:8000/api/v1"

def test_health():
    print("\n--- Testing Health Endpoint ---")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status Code: {response.status_code}")
        print(json.dumps(response.json(), indent=2))
    except Exception as e:
        print(f"Error: {e}")

def test_query(query):
    print(f"\n--- Testing Query: '{query}' ---")
    try:
        start_time = time.time()
        response = requests.post(
            f"{BASE_URL}/query",
            json={"query": query}
        )
        duration = time.time() - start_time
        print(f"Status Code: {response.status_code}")
        print(f"Time Taken: {duration:.2f}s")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {data['response'][:200]}...")
            print(f"Type: {data['query_type']}")
            print(f"Mode: {data['retrieval_mode']}")
            print(f"Provider: {data['llm_provider']}")
        else:
            print(f"Error Body: {response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("Starting Manual API Test...")
    print("Ensure the server is running with: uvicorn app.main:app --reload")
    
    test_health()
    
    test_queries = [
        "What is machine learning?",
        "How is Geoffrey Hinton related to deep learning?",
        "Compare vector RAG and graph RAG."
    ]
    
    for q in test_queries:
        test_query(q)
        time.sleep(1)
