# main.py
import os
import re
import logging
from datetime import datetime

from storage.db import init_db, save_articles
from storage.dedup import cluster_duplicates
from storage.vector_store import init_collection, upsert_articles
from ingestion.marketaux_client import fetch_marketaux_news
from ingestion.alphavantage_client import fetch_alphavantage_news
from ingestion.stockdata_client import fetch_stockdata_news
from ingestion.rss_client import fetch_rss_news
from agents.graph import build_graph
from review.queue import add_to_review_queue
from config import PENDING_DIR, OUTPUTS_DIR

# Set up logging root
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("FinanceNewsAgent.Main")

def slugify(title):
    # Standardise characters to lower alphanumeric and dashes
    s = title.lower()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"[\s-]+", "-", s)
    return s.strip("-")[:60]

def run(force_all=False):
    logger.info("Initializing SQLite database...")
    init_db()
    
    logger.info("Initializing vector store collection...")
    init_collection()

    logger.info("Starting ingestion layer...")
    
    # 1. Rotation Group Scheduler based on current hour
    current_hour = datetime.now().hour
    
    if force_all:
        logger.info("Ingesting all categories (forced comprehensive run)...")
        categories_to_fetch = [
            "equity_markets", "earnings", "rbi_monetary_policy", "gov_finance", 
            "banking", "ipo", "mergers_acquisitions", "mutual_funds", 
            "commodities_currency", "regulatory", "macro_economy", "sector_news", 
            "startups_funding", "global_markets", "taxation_policy", "psu_disinvestment"
        ]
    else:
        # High frequency categories run on every scheduler pass
        categories_to_fetch = ["equity_markets", "earnings", "rbi_monetary_policy"]
        
        # Select rotated group based on hour partition
        group_idx = (current_hour // 4) % 3
        rotation_groups = [
            ["gov_finance", "banking", "ipo", "mutual_funds"],
            ["mergers_acquisitions", "commodities_currency", "regulatory", "macro_economy"],
            ["sector_news", "startups_funding", "global_markets", "taxation_policy", "psu_disinvestment"]
        ]
        selected_rotation = rotation_groups[group_idx]
        categories_to_fetch.extend(selected_rotation)
        logger.info(f"Scheduled rotation run (Hour {current_hour}) - Fetching: {categories_to_fetch}")

    # 2. Ingest news articles for active categories
    all_articles = []
    for cat in categories_to_fetch:
        logger.info(f"Ingesting news category: '{cat}'...")
        try:
            marketaux = fetch_marketaux_news(category=cat, limit=5)
            alphavantage = fetch_alphavantage_news(category=cat, limit=5)
            stockdata = fetch_stockdata_news(category=cat, limit=5)
            rss = fetch_rss_news(category=cat, max_per_feed=5)
            
            cat_articles = marketaux + alphavantage + stockdata + rss
            for a in cat_articles:
                a["category"] = cat
            all_articles.extend(cat_articles)
        except Exception as e:
            logger.error(f"Error fetching news for category '{cat}': {e}")
            
    # Fallback to mock news articles if no articles could be fetched (due to API key limits or empty config)
    if not all_articles:
        logger.warning("No articles fetched from RSS or APIs. Falling back to pre-seeded mock finance articles for testing.")
        from utils import get_mock_news
        all_articles = get_mock_news()

    # Ensure all articles have a category set (fallback classifier check)
    from images.query_map import classify_article_category
    for a in all_articles:
        if "category" not in a or not a["category"]:
            a["category"] = classify_article_category(a["title"], a.get("summary", ""))

    logger.info(f"Ingested {len(all_articles)} total raw articles. Running near-duplicate clustering...")
    # Perform semantic clustering and select representative articles
    unique_articles = cluster_duplicates(all_articles)

    logger.info("Saving unique articles to SQLite DB...")
    new_articles = save_articles(unique_articles)
    logger.info(f"{len(new_articles)} brand new articles ingested and saved.")

    if new_articles:
        logger.info("Indexing new articles in vector store for historical context retrieval...")
        upsert_articles(new_articles)
    else:
        # If no new articles are found, let's reuse recently saved ones to demonstrate the pipeline
        logger.info("No new unique articles to ingest. Fetching recently saved articles from DB to run pipeline...")
        import sqlite3, json
        conn = sqlite3.connect("news.db")
        cursor = conn.execute("SELECT raw_json, category FROM articles ORDER BY ingested_at DESC LIMIT 5")
        rows = cursor.fetchall()
        conn.close()
        new_articles = []
        for row in rows:
            art = json.loads(row[0])
            art["category"] = row[1] or "equity_markets"
            new_articles.append(art)
        
    if not new_articles:
        logger.warning("No articles available to process through the agent pipeline.")
        return

    logger.info("Building LangGraph pipeline...")
    graph = build_graph()
    
    os.makedirs(PENDING_DIR, exist_ok=True)
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    
    # Run the pipeline for up to 5 articles to manage run costs and rate limits
    logger.info(f"Processing up to {min(len(new_articles), 5)} articles through the LangGraph agent pipeline...")
    for idx, article in enumerate(new_articles[:5]):
        logger.info(f"[{idx+1}/{min(len(new_articles), 5)}] Processing: {article['title']} (Category: {article.get('category')})")
        
        state = {"current_article": article}
        try:
            result = graph.invoke(state)
        except Exception as e:
            logger.error(f"LangGraph pipeline failed to run for '{article['title']}': {e}")
            continue
            
        slug = slugify(article["title"])
        filename = f"{PENDING_DIR}/{datetime.now().date()}-{slug}.md"
        
        try:
            with open(filename, "w", encoding="utf-8") as f:
                # Write Cover Image details if found
                if result.get("image"):
                    f.write(f"![{result['image']['alt']}]({result['image']['url']})\n\n")
                    f.write(f"*{result['image']['credit']}*\n\n")
                
                # Write Blog Content
                f.write(result.get("blog_markdown", "# Generation Error"))
                
                # Write original article footer
                f.write(f"\n\n---\n*Original Source: [{article.get('source', 'News Source')}]({article.get('url','')})*")
                
            # Queue the article
            add_to_review_queue(filename, article["title"], result.get("fact_check"))
            logger.info(f"Draft queued for review: {filename}")
        except Exception as e:
            logger.error(f"Failed to write draft file or add to review queue: {e}")
            
    logger.info("Main pipeline run completed.")

if __name__ == "__main__":
    run()
