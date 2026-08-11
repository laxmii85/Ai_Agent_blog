from typing import Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session
import sqlalchemy as sa

from backend.app.db.models import Event, PublishedArticle

def search_previous_publications(db: Session, event_id: int) -> Dict[str, Any]:
    """
    Previous Publication Researcher Node:
    Looks up previously published articles/blogs linked to the event, company, or category.
    This provides editorial memory to avoid repeating background facts.
    Does not use an LLM (deterministic).
    """
    try:
        event = db.query(Event).filter_by(id=event_id).first()
        if not event:
            return {
                "status": "unavailable",
                "source": "PostgreSQL/PublishedArticles",
                "reason": f"Event {event_id} not found",
                "data_freshness": "stale",
                "data": []
            }

        query = db.query(PublishedArticle)

        # Match by company or category
        if event.company_id:
            query = query.filter(PublishedArticle.company_id == event.company_id)
        
        # Order by newest published date
        articles = query.order_by(PublishedArticle.created_at.desc()).limit(5).all()

        formatted_articles = []
        for art in articles:
            formatted_articles.append({
                "id": art.id,
                "title": art.title,
                "slug": art.slug,
                "summary": art.summary,
                "status": art.status,
                "published_at": art.published_at.isoformat() if art.published_at else None
            })

        return {
            "status": "success",
            "source": "PostgreSQL/PublishedArticles",
            "reason": None,
            "data_freshness": "fresh",
            "data": formatted_articles
        }

    except Exception as e:
        return {
            "status": "unavailable",
            "source": "PostgreSQL/PublishedArticles",
            "reason": str(e),
            "data_freshness": "stale",
            "data": []
        }
