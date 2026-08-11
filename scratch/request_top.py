from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.db.session import SessionLocal
from backend.app.db.models import Event

client = TestClient(app)

db = SessionLocal()
try:
    events_count = db.query(Event).count()
    print("PostgreSQL Event count:", events_count)
finally:
    db.close()

response = client.get("/api/news/top?period=all")
print("Status Code:", response.status_code)
print("Response JSON:", response.json())
