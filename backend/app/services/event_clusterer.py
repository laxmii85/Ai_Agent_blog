from typing import Set, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.app.config import settings
from backend.app.db.models import Article, Event, ArticleEntity
from backend.app.services.vector_db import search_similar_articles
from backend.app.services.deduplicator import get_article_categories

def get_article_companies(db: Session, article_id: int) -> Set[int]:
    """
    Helper to retrieve the set of company IDs linked to an article.
    """
    entities = db.query(ArticleEntity).filter_by(article_id=article_id).all()
    return {ent.company_id for ent in entities}

def cluster_article_event(db: Session, article: Article, embedding: list[float]) -> int:
    """
    Groups the article into an existing Event, or creates a new Event.
    Applies vector similarity combined with temporal, entity, and category constraints.
    """
    # 1. Query Qdrant for semantic candidates
    candidates = search_similar_articles(
        vector=embedding,
        limit=5,
        score_threshold=settings.EVENT_SIMILARITY_THRESHOLD,
        region=article.region
    )
    
    article_companies = get_article_companies(db, article.id)
    article_categories = get_article_categories(db, article.id)
    matched_event_id = None
    
    for candidate_point in candidates:
        candidate_id = candidate_point.id
        candidate_article = db.query(Article).filter_by(id=candidate_id).first()
        if not candidate_article:
            continue
            
        if candidate_article.id == article.id:
            continue
            
        # Temporal proximity validation (e.g. within 3 days)
        time_diff = abs(candidate_article.published_at - article.published_at)
        max_diff = timedelta(days=settings.EVENT_TEMPORAL_WINDOW_DAYS)
        if time_diff > max_diff:
            continue
            
        # Company/Entity validation
        candidate_companies = get_article_companies(db, candidate_article.id)
        if article_companies or candidate_companies:
            # If corporate entity is involved, we require company overlap
            overlap = article_companies.intersection(candidate_companies)
            if not overlap:
                continue
                
        # Category validation: if both have categories, they must overlap
        candidate_categories = get_article_categories(db, candidate_article.id)
        if article_categories and candidate_categories:
            overlap = article_categories.intersection(candidate_categories)
            if not overlap:
                continue  # Different categories (e.g. IPO vs Dividend details)
                
        # Match confirmed! Re-use the existing Event ID or create one if the match is unassigned
        if candidate_article.event_id:
            matched_event_id = candidate_article.event_id
            break
        else:
            # Create a shared event for both candidate and current article
            new_event = Event(
                event_type="General",
                title=candidate_article.title,
                event_date=candidate_article.published_at.date(),
                region=candidate_article.region,
                country=candidate_article.country,
                status="active",
                event_time=candidate_article.published_at,
                importance_score=candidate_article.importance_score
            )
            db.add(new_event)
            db.commit()
            
            candidate_article.event_id = new_event.id
            matched_event_id = new_event.id
            break

    if matched_event_id:
        article.event_id = matched_event_id
        db.commit()
        print(f"Article {article.id} associated with existing Event {matched_event_id}")
    else:
        # Create a new Event
        primary_company_id = list(article_companies)[0] if article_companies else None
        
        new_event = Event(
            event_type="General",
            title=article.title,
            company_id=primary_company_id,
            event_date=article.published_at.date(),
            region=article.region,
            country=article.country,
            status="active",
            event_time=article.published_at,
            importance_score=article.importance_score
        )
        db.add(new_event)
        db.commit()
        
        article.event_id = new_event.id
        db.commit()
        matched_event_id = new_event.id
        print(f"Created new Event {matched_event_id} for Article {article.id}")
        
    return matched_event_id
