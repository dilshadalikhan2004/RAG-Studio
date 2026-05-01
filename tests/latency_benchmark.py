import time
import requests
import statistics

BASE_URL = "http://localhost:8000/api/v1"

def measure_latency(query, iterations=10):
    latencies = []
    print(f"\nMeasuring latency for: '{query}' ({iterations} runs)")
    
    for i in range(iterations):
        start = time.time()
        try:
            response = requests.post(f"{BASE_URL}/query", json={"query": query})
            end = time.time()
            if response.status_code == 200:
                metrics = response.json().get("metrics", {})
                retrieval_ms = metrics.get("retrieval_ms", 0)
                total_ms = (end - start) * 1000
                latencies.append(retrieval_ms)
                print(f"  Run {i+1}: Retrieval={retrieval_ms}ms, Total={total_ms:.1f}ms")
            else:
                print(f"  Run {i+1}: FAILED ({response.status_code})")
        except Exception as e:
            print(f"  Run {i+1}: ERROR ({e})")
            
    if latencies:
        print(f"\n--- LATENCY RESULTS ---")
        print(f"Min: {min(latencies):.2f}ms")
        print(f"Max: {max(latencies):.2f}ms")
        print(f"Avg: {statistics.mean(latencies):.2f}ms")
        print(f"Target: <50ms")

if __name__ == "__main__":
    print("Ensure server is running: uvicorn app.main:app --reload")
    measure_latency("What is machine learning?", iterations=5)
    measure_latency("How is Geoffrey Hinton related to AI?", iterations=5)
