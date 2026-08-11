from datetime import datetime
from sqlalchemy.orm import Session
from backend.app.config import settings
from backend.app.db.models import Event, Article, Source, Company

# Configure weights
WEIGHTS = {
    "recency": 0.20,
    "market_impact": 0.20,
    "source_reliability": 0.15,
    "cross_source": 0.15,
    "company_importance": 0.10,
    "novelty": 0.10,
    "category_relevance": 0.10
}

def calculate_event_score(
    db: Session, 
    event: Event, 
    articles: list[Article]
) -> float:
    """
    Calculates the final importance score (0.0 to 100.0) for an Event.
    """
    if not articles:
        return 0.0
        
    now = datetime.utcnow()
    
    # 1. Recency Score (20%) - Linear decay over 3 days (72 hours)
    latest_art_time = max(a.published_at for a in articles)
    hours_diff = (now - latest_art_time).total_seconds() / 3600.0
    recency_score = max(0.0, 100.0 * (1.0 - (hours_diff / 72.0)))
    
    # 2. Market Impact (20%)
    valid_impacts = [a.market_impact_score for a in articles if a.market_impact_score is not None]
    avg_impact = sum(valid_impacts) / len(valid_impacts) if valid_impacts else 0.5
    market_impact_score = avg_impact * 100.0
    
    # 3. Source Reliability (15%)
    source_trusts = [a.source.trust_score for a in articles if a.source is not None]
    max_trust = max(source_trusts) if source_trusts else 0.8
    source_reliability_score = max_trust * 100.0
    
    # 4. Cross-Source Confirmation (15%) - Unique source counts
    unique_sources = {a.source_id for a in articles}
    unique_source_count = len(unique_sources)
    if unique_source_count == 1:
        cross_source_score = 50.0
    elif unique_source_count == 2:
        cross_source_score = 75.0
    elif unique_source_count == 3:
        cross_source_score = 90.0
    else:
        cross_source_score = 100.0
        
    # 5. Company Importance (10%)
    company_score = 50.0
    if event.company_id:
        company = db.query(Company).filter_by(id=event.company_id).first()
        if company:
            if company.tier == "large_cap":
                company_score = 100.0
            elif company.tier == "mid_cap":
                company_score = 50.0
            elif company.tier == "small_cap":
                company_score = 20.0
                
    # 6. Novelty (10%)
    valid_novelty = [a.novelty_score for a in articles if a.novelty_score is not None]
    avg_novelty = sum(valid_novelty) / len(valid_novelty) if valid_novelty else 0.5
    novelty_score = avg_novelty * 100.0
    
    # 7. Category Relevance / Significance (10%)
    valid_sig = [a.significance_score for a in articles if a.significance_score is not None]
    avg_sig = sum(valid_sig) / len(valid_sig) if valid_sig else 0.5
    category_relevance_score = avg_sig * 100.0
    
    # Weighted Sum
    weighted_score = (
        WEIGHTS["recency"] * recency_score +
        WEIGHTS["market_impact"] * market_impact_score +
        WEIGHTS["source_reliability"] * source_reliability_score +
        WEIGHTS["cross_source"] * cross_source_score +
        WEIGHTS["company_importance"] * company_score +
        WEIGHTS["novelty"] * novelty_score +
        WEIGHTS["category_relevance"] * category_relevance_score
    )
    
    # 8. Primary Source Boost (official regulator boosts by 5 points)
    is_primary_avail = any(
        a.source.source_type == "official" or a.source.connector_type in ("sec_edgar", "rbi_official", "sebi_official")
        for a in articles if a.source is not None
    )
    
    if is_primary_avail:
        weighted_score += 5.0
        
    return min(100.0, weighted_score)

def recalculate_event_rankings(db: Session):
    """
    Recalculates scores and update metrics for all active events in the database.
    """
    active_events = db.query(Event).filter_by(status="active").all()
    print(f"Recalculating rankings for {len(active_events)} active events...")
    
    for event in active_events:
        # Fetch articles
        articles = db.query(Article).filter_by(event_id=event.id).all()
        if not articles:
            continue
            
        latest_art_time = max(a.published_at for a in articles)
        unique_sources = {a.source_id for a in articles}
        
        # Check if primary source is available
        is_primary_avail = any(
            a.source.source_type == "official" or a.source.connector_type in ("sec_edgar", "rbi_official", "sebi_official")
            for a in articles if a.source is not None
        )
        
        # Calculate score
        score = calculate_event_score(db, event, articles)
        
        # Save metrics
        event.latest_update_at = latest_art_time
        event.source_count = len(articles)
        event.unique_source_count = len(unique_sources)
        event.primary_source_available = is_primary_avail
        event.importance_score = score
        
    db.commit()
    print("Rankings recalculation completed.")
