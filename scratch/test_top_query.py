from backend.app.db.session import SessionLocal
from backend.app.db.models import Event, Article, Category, Source

db = SessionLocal()
try:
    print("All Events count:", db.query(Event).count())
    print("Active Events count:", db.query(Event).filter(Event.status == "active").count())
    
    # Run the top news query
    query = db.query(Event).filter(Event.status == "active")
    
    # Print dates of active events
    for ev in query.limit(5):
        print(f"Event ID: {ev.id}, Title: {ev.title}, Date: {ev.event_date}, Update At: {ev.latest_update_at}, Status: {ev.status}")
        
    events = query.order_by(Event.importance_score.desc()).all()
    print("Queried Events returned:", len(events))

finally:
    db.close()
