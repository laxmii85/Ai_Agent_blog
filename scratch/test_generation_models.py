import os
from google import genai
from backend.app.config import settings

client = genai.Client(api_key=settings.GEMINI_API_KEY)

models = [
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-2.5-flash-lite"
]

for model in models:
    try:
        response = client.models.generate_content(
            model=model,
            contents="Say hello"
        )
        print(f"Model: {model} -> SUCCESS! Output: {response.text}")
    except Exception as e:
        print(f"Model: {model} -> FAILED: {e}")
