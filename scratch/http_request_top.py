import httpx

try:
    response = httpx.get("http://127.0.0.1:8000/api/news/top?period=all", timeout=5.0)
    print("Status Code:", response.status_code)
    print("Response JSON:")
    import json
    print(json.dumps(response.json(), indent=2))
except Exception as e:
    print(f"HTTP request failed: {e}")
