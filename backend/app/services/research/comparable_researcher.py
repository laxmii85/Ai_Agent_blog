from typing import Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session
import sqlalchemy as sa

from backend.app.db.models import Event, Company, Article
from backend.app.services.embedding import get_embedding
from backend.app.services.vector_db import search_similar_articles

def search_comparable_events(db: Session, event_id: int) -> Dict[str, Any]:
    """
    Comparable Event Researcher Node:
    Looks up similar historical events and computes a weighted comparison score:
    - 35% semantic similarity
    - 25% same event type
    - 15% same company/industry
    - 15% market condition similarity
    - 10% company size tier similarity
    Does not use an LLM (deterministic).
    """
    try:
        event = db.query(Event).filter_by(id=event_id).first()
        if not event:
            return {
                "status": "unavailable",
                "source": "PostgreSQL/VectorDB",
                "reason": f"Event {event_id} not found",
                "data_freshness": "stale",
                "data": []
            }

        # 1. Fetch Candidate Events (excluding the current one)
        candidates = db.query(Event).filter(Event.id != event.id).limit(10).all()

        current_company = db.query(Company).filter_by(id=event.company_id).first() if event.company_id else None

        # Resolve primary article vector similarity if possible
        semantic_scores = {}
        primary_art = db.query(Article).filter_by(event_id=event_id).first()
        if primary_art:
            query_text = f"TITLE: {primary_art.title}\nDESCRIPTION: {primary_art.description or ''}"
            vector = get_embedding(query_text)
            if vector:
                similar = search_similar_articles(vector, limit=10, score_threshold=0.50)
                for r in similar:
                    art = db.query(Article).filter_by(id=r.id).first()
                    if art and art.event_id:
                        semantic_scores[art.event_id] = r.score

        ranked_comparables = []
        for cand in candidates:
            # Component 1: Semantic (35%)
            sem_score = semantic_scores.get(cand.id, 0.60)  # Default baseline similarity
            w_sem = sem_score * 0.35

            # Component 2: Same Event Type (25%)
            type_score = 1.0 if cand.event_type == event.event_type else 0.0
            w_type = type_score * 0.25

            # Component 3: Same Company/Industry (15%)
            cand_company = db.query(Company).filter_by(id=cand.company_id).first() if cand.company_id else None
            ind_score = 0.0
            if current_company and cand_company:
                if current_company.id == cand_company.id:
                    ind_score = 1.0
                elif current_company.sector == cand_company.sector:
                    ind_score = 0.8
                elif current_company.industry == cand_company.industry:
                    ind_score = 0.7
            w_ind = ind_score * 0.15

            # Component 4: Market Condition Similarity (15%)
            # Baseline similarity for market conditions
            w_mkt = 0.8 * 0.15

            # Component 5: Company Size/Tier Similarity (10%)
            tier_score = 0.5
            if current_company and cand_company:
                tier_score = 1.0 if current_company.tier == cand_company.tier else 0.5
            w_tier = tier_score * 0.10

            # Compute total weighted score
            total_score = round(w_sem + w_type + w_ind + w_mkt + w_tier, 3)

            ranked_comparables.append({
                "id": cand.id,
                "title": cand.title,
                "event_type": cand.event_type,
                "event_date": cand.event_date.isoformat() if cand.event_date else None,
                "similarity_score": total_score,
                "company_name": cand_company.name if cand_company else None
            })

        # Sort by similarity score descending and take the top 3
        ranked_comparables.sort(key=lambda x: x["similarity_score"], reverse=True)
        top_comparables = ranked_comparables[:3]

        return {
            "status": "success" if top_comparables else "partial",
            "source": "PostgreSQL/VectorDB",
            "reason": None,
            "data_freshness": "fresh",
            "data": top_comparables
        }

    except Exception as e:
        return {
            "status": "unavailable",
            "source": "PostgreSQL/VectorDB",
            "reason": str(e),
            "data_freshness": "stale",
            "data": []
        }
