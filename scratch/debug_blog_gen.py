from unittest import mock
import qdrant_client

# Mock the QdrantClient constructor to prevent lock conflicts on ./qdrant_data
qdrant_client.QdrantClient = mock.Mock()

from backend.app.db.session import SessionLocal
from backend.app.services.blog_generator import generate_event_blog

db = SessionLocal()
try:
    print("Running blog generation for event 89 with mocked Qdrant client...")
    res = generate_event_blog(db, 89)
    print("SUCCESS RESULT:", res)
except Exception as e:
    import traceback
    traceback.print_exc()
finally:
    db.close()
