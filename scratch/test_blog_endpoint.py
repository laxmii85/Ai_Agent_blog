from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.config import settings

# Override settings for in-memory SQLite testing
settings.QDRANT_PATH = "./test_dbg_qdrant"
settings.QDRANT_COLLECTION = "test_dbg_collection"

from backend.app.db.session import Base
from backend.app.db.models import Source, Article, Company, Event, Category
from backend.app.services.blog_generator import generate_event_blog

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)
db = SessionLocal()

# Seed Category
db.add(Category(id=1, name="Economy", slug="economy"))
# Seed Source
db.add(Source(id=1, name="RBI Press", base_url="http://rbi.org.in", feed_url="http://rbi.org.in/rss", source_type="official", connector_type="rbi_official", trust_score=1.0))
# Seed Company
db.add(Company(id=1, name="US Tech Corp", ticker="USTC", exchange="NASDAQ", tier="large_cap", country="US", sec_cik="0001234567"))
db.commit()

# Setup test event and article
ev = Event(
    id=2,
    event_type="Earnings",
    title="USTC Q4 Release",
    company_id=1,
    event_date=datetime.utcnow().date(),
    region="US",
    status="active",
    latest_update_at=datetime.utcnow()
)
db.add(ev)
db.commit()

art = Article(
    id=2,
    source_id=1,
    event_id=2,
    title="USTC Q4 record earnings",
    url="http://example.com/2",
    content_hash="hash2",
    published_at=datetime.utcnow(),
    market_impact_score=0.8,
    status="processed"
)
cat = db.query(Category).filter_by(slug="economy").first()
art.categories.append(cat)
db.add(art)
db.commit()

from unittest import mock
with mock.patch("backend.app.services.research.historical_events.qdrant_client.retrieve", return_value=[]), \
     mock.patch("backend.app.services.research.researcher.YFinanceProvider.get_stock_history", return_value=None):
    try:
        res = generate_event_blog(db, 2)
        print("SUCCESS:", res)
    except Exception as e:
        import traceback
        traceback.print_exc()
