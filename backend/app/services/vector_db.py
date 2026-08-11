from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from backend.app.config import settings

# Initialize Qdrant client pointing to a local path (in-process SQLite database)
client = QdrantClient(path=settings.QDRANT_PATH)

def init_collection():
    """
    Ensures that the collection exists in Qdrant with the correct dimensions and distance metric.
    """
    collection_name = settings.QDRANT_COLLECTION
    try:
        client.get_collection(collection_name)
    except Exception:
        print(f"Creating Qdrant collection '{collection_name}' with size {settings.GEMINI_EMBEDDING_DIMENSION}...")
        client.create_collection(
            collection_name=collection_name,
            vectors_config=qmodels.VectorParams(
                size=settings.GEMINI_EMBEDDING_DIMENSION,
                distance=qmodels.Distance.COSINE
            )
        )

# Initialize on module load
init_collection()

def upsert_article_vector(article_id: int, vector: List[float], payload: Dict[str, Any]):
    """
    Stores an article vector along with its metadata payload in Qdrant.
    """
    collection_name = settings.QDRANT_COLLECTION
    # Set default object_type
    payload["object_type"] = "article"
    
    client.upsert(
        collection_name=collection_name,
        points=[
            qmodels.PointStruct(
                id=article_id,
                vector=vector,
                payload=payload
            )
        ]
    )

def search_similar_articles(
    vector: List[float], 
    limit: int = 5, 
    score_threshold: float = 0.70, 
    region: Optional[str] = None
) -> List[Any]:
    """
    Searches for semantically similar articles in Qdrant.
    Allows filtering by region metadata.
    """
    collection_name = settings.QDRANT_COLLECTION
    
    # Construct filters
    must_conditions = [
        qmodels.FieldCondition(
            key="object_type",
            match=qmodels.MatchValue(value="article")
        )
    ]
    
    if region:
        must_conditions.append(
            qmodels.FieldCondition(
                key="region",
                match=qmodels.MatchValue(value=region)
            )
        )
        
    query_filter = qmodels.Filter(must=must_conditions)
    
    results = client.search(
        collection_name=collection_name,
        query_vector=vector,
        limit=limit,
        score_threshold=score_threshold,
        query_filter=query_filter
    )
    
    return results
