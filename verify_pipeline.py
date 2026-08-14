# verify_pipeline.py
import os
import shutil
import logging
import sys

# Configure logging to console
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("VerifyPipeline")

def test_rss():
    logger.info("--- Testing RSS Ingestion ---")
    from ingestion.rss_client import fetch_rss_news
    articles = fetch_rss_news(max_per_feed=2)
    if isinstance(articles, list):
        logger.info(f"SUCCESS: Fetched {len(articles)} articles from RSS feeds.")
        if articles:
            logger.info(f"Sample Article: {articles[0]['title']} ({articles[0]['source']})")
        return True
    else:
        logger.error("FAILED: fetch_rss_news did not return a list.")
        return False

def test_dedup():
    logger.info("--- Testing Near-Duplicate Clustering ---")
    from storage.dedup import cluster_duplicates
    
    mock_articles = [
        {
            "title": "RBI keeps policy repo rate unchanged at 6.5%",
            "summary": "The central bank decided to hold rates steady at 6.5% due to inflation pressures.",
            "url": "https://source1.com"
        },
        {
            "title": "RBI holds repo rate steady at 6.5 percent",
            "summary": "Reserve Bank of India Monetary Policy Committee decided to keep the repo rate unchanged at 6.5%.",
            "url": "https://source2.com"
        },
        {
            "title": "Reliance Q1 profit surges by 8 percent",
            "summary": "Reliance Industries reported a net profit growth of 8% for the first quarter.",
            "url": "https://source3.com"
        }
    ]
    
    clustered = cluster_duplicates(mock_articles, similarity_threshold=0.8)
    # The first two articles about RBI repo rate are near-duplicates and should cluster into 1.
    # The third is unique. Total output should be 2.
    logger.info(f"Articles before clustering: {len(mock_articles)}, after clustering: {len(clustered)}")
    if len(clustered) <= 2:
        logger.info("SUCCESS: Near-duplicate articles collapsed successfully.")
        return True
    else:
        logger.error(f"FAILED: Expected 2 or fewer clustered articles, got {len(clustered)}.")
        return False

def test_vector_store():
    logger.info("--- Testing Vector DB (Qdrant Local Path) ---")
    from storage.vector_store import init_collection, upsert_articles, search_similar
    
    # Force clean start for local path to prevent schema locking issues
    if os.path.exists("./qdrant_db"):
        try:
            shutil.rmtree("./qdrant_db")
        except Exception:
            pass
            
    init_collection()
    
    test_articles = [
        {
            "id": "test_id_1",
            "title": "Tata Motors reports 15% growth in vehicle sales",
            "summary": "Tata Motors sales rose by 15% due to strong electric vehicle demand in India.",
            "url": "https://tatamotors.com/news",
            "source": "Tata Press"
        },
        {
            "id": "test_id_2",
            "title": "Gold Prices Surge in Domestic Indian Markets",
            "summary": "Gold prices crossed 75,000 per 10 grams in bullion markets in Mumbai.",
            "url": "https://goldrates.in",
            "source": "Bullion news"
        }
    ]
    
    logger.info("Upserting test articles into vector database...")
    upsert_articles(test_articles)
    
    logger.info("Searching vector store for 'electric cars sales in India'...")
    results = search_similar("electric cars sales in India", top_k=1)
    
    if results:
        logger.info(f"SUCCESS: Qdrant returned search result: '{results[0]['title']}'")
        if "Tata Motors" in results[0]["title"]:
            logger.info("SUCCESS: Vector matching works semantically!")
            return True
        else:
            logger.error(f"FAILED: Search query returned unexpected match: '{results[0]['title']}'")
            return False
    else:
        logger.error("FAILED: Qdrant search returned no results.")
        return False

def test_charts():
    logger.info("--- Testing Price Data & Chart Generation ---")
    from charts.chart_generator import generate_price_trend_chart
    
    chart_info = generate_price_trend_chart("RELIANCE", period="1mo")
    if chart_info:
        logger.info(f"SUCCESS: Generated price chart.")
        logger.info(f"Chart path: {chart_info['path']}")
        logger.info(f"Chart caption: {chart_info['caption']}")
        if os.path.exists(chart_info['path']):
            logger.info("SUCCESS: PNG file exists on disk.")
            return True
        else:
            logger.error("FAILED: PNG file was not written to disk.")
            return False
    else:
        logger.error("FAILED: Price trend chart generation returned None (yfinance data missing?).")
        return False

def test_graph():
    logger.info("--- Testing LangGraph Pipeline ---")
    from agents.graph import build_graph
    
    article = {
        "title": "RBI Holds Policy Repo Rate Steady at 6.5%",
        "summary": "The Monetary Policy Committee of the RBI decided to keep the repo rate unchanged at 6.5% today.",
        "url": "https://rbi.gov.in/policy",
        "source": "RBI Press Releases",
        "published_at": "2026-08-14"
    }
    
    graph = build_graph()
    state = {"current_article": article}
    
    logger.info("Invoking LangGraph pipeline node series...")
    try:
        result = graph.invoke(state)
        logger.info("SUCCESS: LangGraph run completed successfully.")
        
        # Verify markdown draft was created
        if result.get("blog_markdown"):
            logger.info("SUCCESS: Blog markdown generated.")
            logger.info(f"Fact check status: {result.get('fact_check')}")
            return True
        else:
            logger.error("FAILED: blog_markdown was not generated in output state.")
            return False
    except Exception as e:
        logger.error(f"FAILED: LangGraph run raised exception: {e}")
        return False

if __name__ == "__main__":
    logger.info("Starting pipeline components validation...")
    
    tests = [
        ("RSS Client Ingestion", test_rss),
        ("Deduplication Clustering", test_dedup),
        ("Qdrant Vector Store", test_vector_store),
        ("Yahoo Finance Charting", test_charts),
        ("LangGraph AI Agents Flow", test_graph)
    ]
    
    failed_tests = []
    
    for name, test_func in tests:
        print("\n" + "="*50)
        try:
            success = test_func()
            if not success:
                failed_tests.append(name)
        except Exception as e:
            logger.error(f"Test {name} crashed with exception: {e}", exc_info=True)
            failed_tests.append(name)
            
    print("\n" + "="*50)
    if not failed_tests:
        logger.info("ALL PIPELINE COMPONENT TESTS PASSED SUCCESSFULLY!")
        sys.exit(0)
    else:
        logger.error(f"SOME TESTS FAILED: {', '.join(failed_tests)}")
        sys.exit(1)
