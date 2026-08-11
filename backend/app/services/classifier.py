from sqlalchemy.orm import Session
from backend.app.db.models import Article, Category, Company, ArticleEntity
from backend.app.services.llm_service import classify_article, ArticleAnalysis

def run_article_classification(db: Session, article: Article) -> bool:
    """
    Orchestrates the classification, category mapping, and entity extraction
    for a collected article, using the Gemini API.
    """
    analysis = classify_article(article.title, article.description)
    if not analysis:
        # Fallback state if LLM API is unavailable
        article.status = "ai_processing_pending"
        db.commit()
        return False
        
    # 1. Map Categories
    # Fetch primary category
    primary_cat = db.query(Category).filter_by(slug=analysis.primary_category).first()
    if primary_cat:
        if primary_cat not in article.categories:
            article.categories.append(primary_cat)
            
    # Fetch secondary categories
    for slug in analysis.secondary_categories:
        cat = db.query(Category).filter_by(slug=slug).first()
        if cat and cat not in article.categories:
            article.categories.append(cat)
            
    # 2. Map Companies (Entities)
    # Track company matches to avoid duplicate relationships
    matched_company_ids = set()
    
    # Check by ticker first
    for ticker in analysis.tickers:
        company = db.query(Company).filter(Company.ticker.ilike(ticker)).first()
        if company and company.id not in matched_company_ids:
            ent = ArticleEntity(
                article_id=article.id,
                company_id=company.id,
                entity_type="primary_subject",
                relevance_score=1.0
            )
            db.add(ent)
            matched_company_ids.add(company.id)
            
    # Check by company name next
    for co_name in analysis.companies:
        # Simple ilike match or partial match
        company = db.query(Company).filter(Company.name.ilike(co_name)).first()
        if not company:
            company = db.query(Company).filter(Company.name.ilike(f"%{co_name}%")).first()
            
        if company and company.id not in matched_company_ids:
            ent = ArticleEntity(
                article_id=article.id,
                company_id=company.id,
                entity_type="mentioned",
                relevance_score=0.8
            )
            db.add(ent)
            matched_company_ids.add(company.id)
            
    # 3. Save scores and update status
    article.market_impact_score = analysis.market_impact_score
    article.novelty_score = analysis.novelty_score
    article.significance_score = analysis.significance_score
    article.classification_confidence = analysis.classification_confidence
    article.status = "classified"
    
    db.commit()
    print(f"Article {article.id} successfully classified with confidence {analysis.classification_confidence:.2f}")
    return True
