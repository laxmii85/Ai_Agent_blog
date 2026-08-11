import os
from google import genai
from backend.app.config import settings

client = genai.Client(api_key=settings.GEMINI_API_KEY)

# Let's test with config
try:
    res = client.models.embed_content(
        model="text-embedding-004",
        contents="Hello World"
    )
    print("Default text-embedding-004 success without models/ prefix!")
except Exception as e:
    print(f"text-embedding-004 failed: {e}")

try:
    res = client.models.embed_content(
        model="text-embedding-004",
        contents="Hello World",
        config=dict(output_dimensionality=768)
    )
    print(f"text-embedding-004 with 768 successful!")
except Exception as e:
    print(f"text-embedding-004 with 768 failed: {e}")

try:
    res = client.models.embed_content(
        model="gemini-embedding-001",
        contents="Hello World",
        config=dict(output_dimensionality=768)
    )
    print(f"gemini-embedding-001 with 768 success! Len: {len(res.embeddings[0].values)}")
except Exception as e:
    print(f"gemini-embedding-001 with 768 failed: {e}")
