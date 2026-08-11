from typing import Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session
import sqlalchemy as sa

from backend.app.db.models import Article, Event, Category, Company
from backend.app.services.embedding import get_embedding
from backend.app.services.vector_db import search_similar_articles

def search_history(db: Session, event_id: int) -> Dict[str, Any]:
    """
    Historical News Researcher Node:
    Searches PostgreSQL for historical events and articles, and Qdrant for semantic similarity.
    Does not use an LLM (deterministic).
    """
    try:
        event = db.query(Event).filter_by(id=event_id).first()
        if not event:
            return {
                "status": "unavailable",
                "source": "PostgreSQL/Qdrant",
                "reason": f"Event {event_id} not found",
                "data_freshness": "stale",
                "data": []
            }

        # 1. PostgreSQL Search by Entity and Event Type
        past_events = []
        if event.company_id:
            # Company-specific past events (excluding current)
            past_events = db.query(Event).filter(
                Event.company_id == event.company_id,
                Event.id != event.id
            ).order_by(Event.event_date.desc()).limit(5).all()
        else:
            # Category/Event-type specific past events
            past_events = db.query(Event).filter(
                Event.event_type == event.event_type,
                Event.id != event.id
            ).order_by(Event.event_date.desc()).limit(5).all()

        # 2. Semantic Search on primary article
        semantic_articles = []
        primary_art = db.query(Article).filter_by(event_id=event_id, status="processed").first()
        if not primary_art:
            primary_art = db.query(Article).filter_by(event_id=event_id).first()

        if primary_art:
            query_text = f"TITLE: {primary_art.title}\nDESCRIPTION: {primary_art.description or ''}"
            vector = get_embedding(query_text)
            if vector:
                similar = search_similar_articles(vector, limit=5, score_threshold=0.60)
                for r in similar:
                    if r.id != primary_art.id:
                        art = db.query(Article).filter_by(id=r.id).first()
                        if art:
                            semantic_articles.append({
                                "id": art.id,
                                "title": art.title,
                                "published_at": art.published_at.isoformat() if art.published_at else None,
                                "url": art.url,
                                "similarity_score": r.score
                            })

        # Format final payload
        data = {
            "past_events": [
                {
                    "id": pe.id,
                    "title": pe.title,
                    "event_type": pe.event_type,
                    "event_date": pe.event_date.isoformat() if pe.event_date else None,
                    "importance_score": pe.importance_score
                } for pe in past_events
            ],
            "similar_articles": semantic_articles
        }

        return {
            "status": "success",
            "source": "PostgreSQL/Qdrant",
            "reason": None,
            "data_freshness": "fresh",
            "data": data
        }

    except Exception as e:
        return {
            "status": "unavailable",
            "source": "PostgreSQL/Qdrant",
            "reason": str(e),
            "data_freshness": "stale",
            "data": []
        }
