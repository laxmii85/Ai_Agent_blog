# storage/dedup.py
import logging
from config import EMBED_MODEL

logger = logging.getLogger("FinanceNewsAgent.Dedup")
_embedder = None

def get_embedder():
    global _embedder
    if _embedder is None:
        logger.info("Initializing SentenceTransformer model for deduplication...")
        from sentence_transformers import SentenceTransformer
        _embedder = SentenceTransformer(EMBED_MODEL)
    return _embedder

def cluster_duplicates(articles, similarity_threshold=0.85):
    """
    Cluster and collapse near-duplicate articles using semantic similarity of their titles and summaries.
    """
    if not articles:
        return []
        
    try:
        from sentence_transformers import util
        embedder = get_embedder()
        
        texts = [f"{a['title']}. {a.get('summary','')}" for a in articles]
        embeddings = embedder.encode(texts, convert_to_tensor=True, show_progress_bar=False)
        sim_matrix = util.cos_sim(embeddings, embeddings)

        assigned = [False] * len(articles)
        representatives = []
        
        for i in range(len(articles)):
            if assigned[i]:
                continue
            cluster = [i]
            for j in range(i + 1, len(articles)):
                if not assigned[j] and sim_matrix[i][j] >= similarity_threshold:
                    cluster.append(j)
                    assigned[j] = True
            assigned[i] = True
            
            # Select the article with the longest summary as the cluster representative
            best = max(cluster, key=lambda idx: len(articles[idx].get("summary", "")))
            representatives.append(articles[best])
            
        logger.info(f"Deduplicated {len(articles)} articles down to {len(representatives)} clusters.")
        return representatives
    except Exception as e:
        logger.error(f"Semantic deduplication failed, returning original list: {e}")
        return articles
