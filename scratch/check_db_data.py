from backend.app.db.session import SessionLocal
from backend.app.db.models import Event, Article, Source, Company

db = SessionLocal()
try:
    events_count = db.query(Event).count()
    articles_count = db.query(Article).count()
    sources_count = db.query(Source).count()
    companies_count = db.query(Company).count()
    
    print(f"PostgreSQL counts:")
    print(f"  Events: {events_count}")
    print(f"  Articles: {articles_count}")
    print(f"  Sources: {sources_count}")
    print(f"  Companies: {companies_count}")
    
    if events_count > 0:
        first_event = db.query(Event).first()
        print(f"First Event: {first_event.title} (status: {first_event.status})")
    
    if articles_count > 0:
        first_art = db.query(Article).first()
        print(f"First Article: {first_art.title} (status: {first_art.status}, event_id: {first_art.event_id})")

finally:
    db.close()
