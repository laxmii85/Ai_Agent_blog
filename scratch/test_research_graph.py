import tempfile
from datetime import datetime
from unittest import mock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.config import settings
settings.QDRANT_PATH = tempfile.mkdtemp()
settings.QDRANT_COLLECTION = "test_research_graph_collection"
settings.GEMINI_EMBEDDING_DIMENSION = 4

from backend.app.db.session import Base
from backend.app.db.models import Source, Article, Company, Event, Category, PublishedArticle
from backend.app.services.research.researcher import build_research_packet

# Setup in-memory DB
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)
db = TestingSessionLocal()

db.add(Category(id=1, name="Economy", slug="economy"))
db.add(Source(id=1, name="RBI Press", base_url="http://rbi.org.in", feed_url="http://rbi.org.in/rss", source_type="official", connector_type="rbi_official", trust_score=1.0))
db.add(Company(id=1, name="US Tech Corp", ticker="USTC", exchange="NASDAQ", tier="large_cap", country="US", sec_cik="0001234567"))
db.commit()

# Create test event
ev = Event(
    id=1,
    event_type="Earnings",
    title="USTC Q4 Earnings Release",
    company_id=1,
    event_date=datetime.utcnow().date(),
    region="US",
    status="active",
    latest_update_at=datetime.utcnow()
)
db.add(ev)
db.commit()

# Create article representing this event
art = Article(
    id=1,
    source_id=1,
    event_id=1,
    title="US Tech Corp announces record revenue in Q4",
    description="Filing details.",
    url="http://example.com/1",
    content_hash="hash1",
    published_at=datetime.utcnow(),
    market_impact_score=0.9,
    novelty_score=0.8,
    significance_score=0.95,
    status="processed"
)
cat = db.query(Category).filter_by(slug="economy").first()
art.categories.append(cat)
db.add(art)

prev_pub = PublishedArticle(
    id=10,
    title="USTC Q3 Revenue Analysis",
    slug="ustc-q3-revenue-analysis",
    content="Published content...",
    category_id=1,
    company_id=1,
    status="published"
)
db.add(prev_pub)
db.commit()

# Run build_research_packet and inspect LangGraph execution state
with mock.patch("backend.app.services.research.historical_events.qdrant_client.retrieve", return_value=[]), \
     mock.patch("backend.app.services.research.market_researcher.YFinanceProvider.get_stock_history", return_value={"ticker": "USTC", "prices": []}):

    from backend.app.services.research.research_graph import research_graph
    
    initial_state = {
        "event_id": 1,
        "db_session": db,
        "historical_results": {},
        "official_results": {},
        "market_results": {},
        "macro_results": {},
        "comparable_results": {},
        "publication_results": {},
    }
    
    print("Invoking graph...")
    try:
        output = research_graph.invoke(initial_state)
        print("KEYS IN OUTPUT:", list(output.keys()))
        print("historical_results:", output.get("historical_results"))
        print("market_results:", output.get("market_results"))
        print("compiled_packet:", output.get("compiled_packet"))
    except Exception as e:
        import traceback
        traceback.print_exc()
