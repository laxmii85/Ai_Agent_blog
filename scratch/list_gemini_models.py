import os
from google import genai
from backend.app.config import settings

client = genai.Client(api_key=settings.GEMINI_API_KEY)

try:
    for m in client.models.list():
        print(m.name)
except Exception as e:
    print(f"Failed to list models: {e}")
