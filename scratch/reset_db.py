import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from backend.app.db.session import engine, Base
from backend.app.db.init_db import seed_database

def reset_db():
    print("Dropping all tables in PostgreSQL...")
    Base.metadata.drop_all(bind=engine)
    print("Creating all tables in PostgreSQL with updated schema...")
    Base.metadata.create_all(bind=engine)
    print("Seeding initial data (categories, sources, companies, admin user)...")
    seed_database()
    print("Database reset and seeded successfully!")

if __name__ == "__main__":
    reset_db()
