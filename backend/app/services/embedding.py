import os
from typing import Optional
from google import genai
from backend.app.config import settings

# Initialize GenAI client
client = None
if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY not in ("mock_key", "your_gemini_api_key_here", ""):
    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
    except Exception as e:
        print(f"Error initializing google-genai client: {e}")

def generate_embedding_text(title: str, description: Optional[str], source_name: str) -> str:
    """
    Constructs a clean, structured string representing the article's core semantic context.
    """
    desc = description or ""
    return f"TITLE: {title.strip()}\nDESCRIPTION: {desc.strip()}\nSOURCE: {source_name.strip()}"

def get_embedding(text: str) -> Optional[list[float]]:
    """
    Generates a text embedding vector using the Google GenAI SDK and text-embedding-004.
    Falls back to a deterministic mock vector of correct dimensions if the client is not configured or fails.
    """
    if not client:
        return _local_deterministic_mock_vector(text)
        
    try:
        response = client.models.embed_content(
            model=settings.GEMINI_EMBEDDING_MODEL,
            contents=text,
            config=dict(output_dimensionality=settings.GEMINI_EMBEDDING_DIMENSION)
        )
        if response and hasattr(response, "embedding") and response.embedding:
            return response.embedding.values
        elif response and hasattr(response, "embeddings") and response.embeddings:
            return response.embeddings[0].values
        else:
            print("Received empty or invalid response structure from GenAI embedding API.")
            return _local_deterministic_mock_vector(text)
    except Exception as e:
        print(f"Error calling Gemini Embedding API: {e}. Using fallback deterministic mock vector.")
        return _local_deterministic_mock_vector(text)

def _local_deterministic_mock_vector(text: str) -> list[float]:
    """Generates a deterministic float vector based on text SHA256 hash."""
    import hashlib
    h = hashlib.sha256(text.encode('utf-8')).digest()
    dim = getattr(settings, "GEMINI_EMBEDDING_DIMENSION", 768)
    values = []
    for i in range(dim):
        byte_val = h[i % len(h)]
        val = (byte_val / 127.5) - 1.0
        values.append(val)
    return values
