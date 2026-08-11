import os
from datetime import datetime, timedelta
from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import sqlalchemy as sa
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.db.session import get_db, SessionLocal
from backend.app.db.models import Source, Event, Article, Category, Company, AdminUser, PublishedArticle, ArticleVersion
from backend.app.services.embedding import get_embedding
from backend.app.services.vector_db import search_similar_articles

app = FastAPI(title="FinTrade AI News API", version="0.1")

@app.get("/api/news/sources")
def get_sources(db: Session = Depends(get_db)):
    sources = db.query(Source).filter_by(is_active=True).all()
    return [{"id": s.id, "name": s.name, "source_type": s.source_type} for s in sources]

@app.get("/api/news/search")
def search_news(
    q: str = Query(None),
    date: str = Query(None),
    from_date: str = Query(None),
    to_date: str = Query(None),
    category: str = Query(None),
    region: str = Query(None),
    company: str = Query(None),
    event_type: str = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(Article)
    
    if q:
        query = query.filter(
            sa.or_(
                Article.title.ilike(f"%{q}%"),
                Article.description.ilike(f"%{q}%"),
                Article.content.ilike(f"%{q}%")
            )
        )
        
    if date:
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
            query = query.filter(sa.func.date(Article.published_at) == target_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")
            
    if from_date:
        try:
            start_dt = datetime.strptime(from_date, "%Y-%m-%d")
            query = query.filter(Article.published_at >= start_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid from_date format. Use YYYY-MM-DD.")
            
    if to_date:
        try:
            end_dt = datetime.strptime(to_date, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(Article.published_at < end_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid to_date format. Use YYYY-MM-DD.")
            
    if category:
        query = query.join(Article.categories).filter(Category.slug == category)
        
    if region:
        query = query.filter(Article.region.ilike(region))
        
    if company:
        query = query.filter(
            sa.or_(
                Article.ticker.ilike(company),
                Article.company_name.ilike(f"%{company}%")
            )
        )
        
    if event_type:
        query = query.join(Event, Article.event_id == Event.id).filter(Event.event_type.ilike(event_type))
        
    articles = query.order_by(Article.published_at.desc()).limit(limit).all()
    
    return [
        {
            "id": art.id,
            "title": art.title,
            "description": art.description,
            "published_at": art.published_at.isoformat() if art.published_at else None,
            "url": art.url,
            "source_name": art.source.name if art.source else "Unknown",
            "ticker": art.ticker,
            "company_name": art.company_name,
            "document_type": art.document_type,
            "article_type": art.article_type,
            "region": art.region,
            "attachment_url": art.attachment_url
        } for art in articles
    ]

@app.get("/api/news/semantic-search")
def semantic_search_news(
    query: str = Query(..., description="Semantic query text"),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    emb = get_embedding(query)
    if not emb:
        raise HTTPException(status_code=500, detail="Failed to generate query embedding.")
        
    results = search_similar_articles(emb, limit=limit)
    
    response_list = []
    for r in results:
        art = db.query(Article).filter_by(id=r.id).first()
        if art:
            response_list.append({
                "id": art.id,
                "title": art.title,
                "description": art.description,
                "published_at": art.published_at.isoformat() if art.published_at else None,
                "url": art.url,
                "source_name": art.source.name if art.source else "Unknown",
                "similarity_score": r.score,
                "ticker": art.ticker,
                "company_name": art.company_name,
                "document_type": art.document_type,
                "article_type": art.article_type
            })
    return response_list

@app.get("/api/news/top")
def get_top_news(
    category: str = Query(None, description="Category slug (e.g. 'ipo', 'banking', 'economy')"),
    region: str = Query(None, description="Region code (e.g. 'IN', 'US')"),
    source_id: int = Query(None, description="Source ID filter"),
    limit: int = Query(20, ge=1, le=100, description="Max number of events to return"),
    period: str = Query("today", description="Time period filter: 'today', 'week', 'month', 'all'"),
    db: Session = Depends(get_db)
):
    query = db.query(Event).filter(Event.status == "active")
    
    # Track joins to prevent duplicate table mappings in SQLAlchemy
    joined_article = False
    
    # Filter by category slug
    if category:
        query = query.join(Article).join(Article.categories).filter(Category.slug == category)
        joined_article = True
        
    # Filter by source_id
    if source_id:
        if not joined_article:
            query = query.join(Article)
        query = query.filter(Article.source_id == source_id)
        
    # Filter by region
    if region:
        query = query.filter(Event.region.ilike(region))
        
    # Apply temporal period filter
    now = datetime.utcnow()
    if period == "today":
        cutoff = now - timedelta(days=1)
        query = query.filter(Event.latest_update_at >= cutoff)
    elif period == "week":
        cutoff = now - timedelta(days=7)
        query = query.filter(Event.latest_update_at >= cutoff)
    elif period == "month":
        cutoff = now - timedelta(days=30)
        query = query.filter(Event.latest_update_at >= cutoff)
        
    # Order by importance score
    events = query.order_by(Event.importance_score.desc()).limit(limit).all()
    
    results = []
    for ev in events:
        # Load articles for that event
        ev_articles = db.query(Article).filter_by(event_id=ev.id).all()
        non_duplicates = [a for a in ev_articles if a.status != "duplicate"]
        
        # Primary article selection: pick highest market impact or significance
        primary_art = None
        if non_duplicates:
            primary_art = max(non_duplicates, key=lambda a: a.market_impact_score or 0.0)
        elif ev_articles:
            primary_art = ev_articles[0]
            
        # Build sources list
        sources_list = []
        for art in ev_articles:
            if art.source:
                sources_list.append({
                    "name": art.source.name,
                    "url": art.url,
                    "type": art.source.source_type,
                    "is_duplicate": art.status == "duplicate"
                })
                
        # Load company details if linked
        linked_company = None
        if ev.company_id:
            company = db.query(Company).filter_by(id=ev.company_id).first()
            if company:
                linked_company = {
                    "name": company.name,
                    "ticker": company.ticker,
                    "exchange": company.exchange,
                    "tier": company.tier
                }
                
        results.append({
            "event_id": ev.id,
            "title": ev.title,
            "event_type": ev.event_type,
            "importance_score": round(ev.importance_score or 0.0, 1),
            "latest_update": ev.latest_update_at.isoformat() if ev.latest_update_at else None,
            "source_count": ev.source_count,
            "unique_source_count": ev.unique_source_count,
            "primary_source_available": ev.primary_source_available,
            "company": linked_company,
            "primary_article": {
                "title": primary_art.title,
                "description": primary_art.description,
                "url": primary_art.url,
                "published_at": primary_art.published_at.isoformat()
            } if primary_art else None,
            "sources": sources_list
        })
        
    return results

from backend.app.services.research.researcher import build_research_packet

@app.get("/api/news/events/{event_id}/research")
def get_event_research(event_id: int, db: Session = Depends(get_db)):
    try:
        packet = build_research_packet(db, event_id)
        return packet.model_dump()
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

from backend.app.services.blog_generator import generate_event_blog

@app.post("/api/news/events/{event_id}/blog")
def post_event_blog(event_id: int, db: Session = Depends(get_db)):
    try:
        result = generate_event_blog(db, event_id)
        return result
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- STEP 7 ADMIN EDITORIAL LIFE-CYCLE ENDPOINTS ---

from backend.app.services.security import verify_password, create_access_token, decode_access_token, hash_password
from backend.app.services.publish import WebsitePublisher

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

# Seeding default admin user on startup
@app.on_event("startup")
def startup_event():
    db = SessionLocal()
    try:
        admin = db.query(AdminUser).filter_by(email="admin@fintrade.ai").first()
        if not admin:
            hashed = hash_password("admin123")
            db.add(AdminUser(
                email="admin@fintrade.ai",
                password_hash=hashed,
                name="FinTrade Admin",
                is_active=True
            ))
            db.commit()
            print("Seeded default admin user: admin@fintrade.ai / admin123")
    except Exception as e:
        print(f"Error seeding admin user on startup: {e}")
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired access token")
    email = payload.get("sub")
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token claims")
    user = db.query(AdminUser).filter_by(email=email).first()
    if not user:
        raise HTTPException(status_code=401, detail="Admin user not found")
    return user

class LoginRequest(BaseModel):
    email: str
    password: str

@app.post("/api/auth/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(AdminUser).filter_by(email=form_data.username).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    token = create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer"}

@app.post("/api/auth/login-json")
def login_json(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(AdminUser).filter_by(email=req.email).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    token = create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/api/admin/articles/{article_id}")
def get_admin_article(article_id: int, db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user)):
    art = db.query(PublishedArticle).filter_by(id=article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Article not found")
    return {
        "id": art.id,
        "title": art.title,
        "content": art.content,
        "status": art.status,
        "editorial_angle": art.editorial_angle,
        "slug": art.slug
    }

class ArticleUpdate(BaseModel):
    title: str
    content: str

@app.put("/api/admin/articles/{article_id}")
def update_admin_article(article_id: int, req: ArticleUpdate, db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user)):
    art = db.query(PublishedArticle).filter_by(id=article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Article not found")
    
    art.title = req.title
    art.content = req.content
    art.updated_at = datetime.utcnow()
    
    # Calculate next version number
    max_ver = db.query(sa.func.max(ArticleVersion.version)).filter_by(published_article_id=article_id).scalar() or 0
    next_ver = max_ver + 1
    
    new_version = ArticleVersion(
        published_article_id=article_id,
        version=next_ver,
        content=req.content,
        status_snapshot=art.status
    )
    db.add(new_version)
    db.commit()
    return {"status": "updated", "version": next_ver}

@app.get("/api/admin/articles/{article_id}/versions")
def get_article_versions(article_id: int, db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user)):
    versions = db.query(ArticleVersion).filter_by(published_article_id=article_id).order_by(ArticleVersion.version.desc()).all()
    return [
        {
            "id": v.id,
            "version": v.version,
            "created_at": v.created_at.isoformat(),
            "status_snapshot": v.status_snapshot
        } for v in versions
    ]

@app.post("/api/admin/articles/{article_id}/versions/{version_id}/restore")
def restore_article_version(article_id: int, version_id: int, db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user)):
    art = db.query(PublishedArticle).filter_by(id=article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Article not found")
    ver = db.query(ArticleVersion).filter_by(published_article_id=article_id, id=version_id).first()
    if not ver:
        raise HTTPException(status_code=404, detail="Version not found")
    
    art.content = ver.content
    art.updated_at = datetime.utcnow()
    db.commit()
    return {"status": "restored", "version": ver.version}

@app.post("/api/admin/articles/{article_id}/approve")
def approve_article(article_id: int, db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user)):
    art = db.query(PublishedArticle).filter_by(id=article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Article not found")
    art.status = "approved"
    art.approved_at = datetime.utcnow()
    db.commit()
    return {"status": "approved"}

@app.post("/api/admin/articles/{article_id}/reject")
def reject_article(article_id: int, db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user)):
    art = db.query(PublishedArticle).filter_by(id=article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Article not found")
    art.status = "rejected"
    db.commit()
    return {"status": "rejected"}

@app.post("/api/admin/articles/{article_id}/publish")
def publish_article(article_id: int, db: Session = Depends(get_db), current_user: AdminUser = Depends(get_current_user)):
    art = db.query(PublishedArticle).filter_by(id=article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Article not found")
    art.status = "published"
    art.published_at = datetime.utcnow()
    
    publisher = WebsitePublisher()
    pub_url = publisher.publish(art)
    art.published_url = pub_url
    
    db.commit()
    return {"status": "published", "url": pub_url}

from fastapi import BackgroundTasks
from backend.app.sources.orchestrator import run_collector_pipeline

def bg_run_pipeline(db_session_factory):
    db = db_session_factory()
    try:
        run_collector_pipeline(db)
    except Exception as e:
        print(f"Background pipeline execution failed: {e}")
    finally:
        db.close()

@app.post("/api/admin/pipeline/run")
def trigger_ingestion_pipeline(background_tasks: BackgroundTasks, current_user: AdminUser = Depends(get_current_user)):
    background_tasks.add_task(bg_run_pipeline, SessionLocal)
    return {"status": "started", "message": "News ingestion sync has been started in the background."}

# --- STATIC CONTENT ROUTING (MOUNTED LAST) ---

# Static files mount
static_dir = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

app.mount("/static", StaticFiles(directory=static_dir), name="static")
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static_root")



