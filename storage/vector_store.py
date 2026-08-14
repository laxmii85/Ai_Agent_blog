# storage/vector_store.py
import logging
from qdrant_client.models import Distance, VectorParams, PointStruct
from config import QDRANT_URL, QDRANT_API_KEY, QDRANT_COLLECTION, EMBED_MODEL, LOCAL_QDRANT_PATH

logger = logging.getLogger("FinanceNewsAgent.VectorStore")
_client = None
_embedder = None

def get_qdrant_client():
    global _client
    if _client is None:
        from qdrant_client import QdrantClient
        if QDRANT_URL:
            logger.info(f"Connecting to Qdrant Cloud at {QDRANT_URL}...")
            _client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
        else:
            logger.info(f"QDRANT_URL is missing. Initializing local disk-backed Qdrant DB at '{LOCAL_QDRANT_PATH}'...")
            _client = QdrantClient(path=LOCAL_QDRANT_PATH)
    return _client

def get_embedder():
    global _embedder
    if _embedder is None:
        logger.info("Initializing SentenceTransformer model for vector store...")
        from sentence_transformers import SentenceTransformer
        _embedder = SentenceTransformer(EMBED_MODEL)
    return _embedder

def init_collection():
    client = get_qdrant_client()
    try:
        if not client.collection_exists(QDRANT_COLLECTION):
            logger.info(f"Creating Qdrant collection: {QDRANT_COLLECTION}...")
            client.create_collection(
                collection_name=QDRANT_COLLECTION,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE)
            )
            logger.info(f"Collection {QDRANT_COLLECTION} initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize Qdrant collection: {e}")

def embed_text(text: str):
    embedder = get_embedder()
    return embedder.encode(text).tolist()

def upsert_articles(articles):
    if not articles:
        return
    client = get_qdrant_client()
    init_collection()
    
    try:
        import uuid
        points = []
        for a in articles:
            vector = embed_text(f"{a['title']}. {a.get('summary','')}")
            # Ensure ID is a valid deterministic UUID for Qdrant
            qdrant_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, a["id"]))
            points.append(
                PointStruct(
                    id=qdrant_id, 
                    vector=vector, 
                    payload=a
                )
            )
        
        if points:
            client.upsert(collection_name=QDRANT_COLLECTION, points=points)
            logger.info(f"Successfully indexed {len(points)} articles in Qdrant.")
    except Exception as e:
        logger.error(f"Failed to upsert articles to Qdrant: {e}")

def search_similar(query_text, top_k=5, exclude_id=None):
    client = get_qdrant_client()
    init_collection()
    
    try:
        vec = embed_text(query_text)
        # Search using unified query_points API
        results = client.query_points(collection_name=QDRANT_COLLECTION, query=vec, limit=top_k + 1)
        
        # Ensure we check the original article id if exclude_id is passed
        import uuid
        exclude_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, exclude_id)) if exclude_id else None
        
        # In results.points, r.id is the UUID string
        hits = [r.payload for r in results.points if str(r.id) != exclude_uuid]
        logger.info(f"Found {len(hits)} similar articles in Qdrant.")
        return hits[:top_k]
    except Exception as e:
        logger.error(f"Qdrant search query failed: {e}")
        return []

