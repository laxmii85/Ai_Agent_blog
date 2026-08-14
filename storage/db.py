# storage/db.py
import sqlite3
import hashlib
import json
import logging
from datetime import datetime
from config import DB_PATH

logger = logging.getLogger("FinanceNewsAgent.DB")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    try:
        # Create articles table (including category)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id TEXT PRIMARY KEY, 
                title TEXT, 
                summary TEXT, 
                url TEXT,
                source TEXT, 
                published_at TEXT, 
                category TEXT,
                raw_json TEXT, 
                ingested_at TEXT
            )
        """)
        conn.commit()
        
        # Schema migration helper: verify if the 'category' column exists
        cursor = conn.execute("PRAGMA table_info(articles)")
        columns = [info[1] for info in cursor.fetchall()]
        if "category" not in columns:
            logger.info("Migrating SQLite DB: Adding 'category' column to articles table...")
            conn.execute("ALTER TABLE articles ADD COLUMN category TEXT")
            conn.commit()
            logger.info("Migration successful.")
    except Exception as e:
        logger.error(f"Failed to initialize SQLite database: {e}")
    finally:
        conn.close()

def _hash_id(article):
    title = article.get("title", "")
    url = article.get("url", "") or ""
    return hashlib.sha256((title + url).encode('utf-8')).hexdigest()

def save_articles(articles):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    new_articles = []
    
    try:
        for a in articles:
            aid = _hash_id(a)
            # Check if already exists in DB
            cursor = conn.execute("SELECT 1 FROM articles WHERE id=?", (aid,))
            if cursor.fetchone():
                continue
                
            conn.execute(
                "INSERT INTO articles VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    aid, 
                    a["title"], 
                    a.get("summary", ""), 
                    a.get("url", ""),
                    a.get("source", ""), 
                    a.get("published_at", ""),
                    a.get("category", "equity_markets"),
                    json.dumps(a), 
                    datetime.utcnow().isoformat()
                )
            )
            a["id"] = aid
            new_articles.append(a)
        conn.commit()
        logger.info(f"Saved {len(new_articles)} new unique articles to SQLite.")
    except Exception as e:
        logger.error(f"Error saving articles to SQLite: {e}")
        conn.rollback()
    finally:
        conn.close()
        
    return new_articles
