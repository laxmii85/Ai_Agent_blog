import tempfile
from datetime import datetime
from unittest import mock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from backend.app.config import settings
settings.QDRANT_PATH = tempfile.mkdtemp()
settings.QDRANT_COLLECTION = "test_blog_collection"
settings.GEMINI_EMBEDDING_DIMENSION = 4

from backend.app.db.session import Base, get_db
from backend.app.db.models import Source, Article, Company, Event, Category
from backend.app.main import app

# Database Setup
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)
db = TestingSessionLocal()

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

def override_get_db():
    try:
        yield db
    finally:
        pass
app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

with mock.patch("backend.app.services.research.historical_events.qdrant_client.retrieve", return_value=[]), \
     mock.patch("backend.app.services.research.researcher.YFinanceProvider.get_stock_history", return_value=None):
    
    response = client.post("/api/news/events/2/blog")
    print("STATUS CODE:", response.status_code)
    if response.status_code != 200:
        print("RESPONSE:", response.text)
