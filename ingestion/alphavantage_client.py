# ingestion/alphavantage_client.py
import logging
from config import ALPHAVANTAGE_KEY
from utils import safe_get

logger = logging.getLogger("FinanceNewsAgent.AlphaVantage")

ALPHAVANTAGE_CATEGORY_TOPICS = {
    "equity_markets": "earnings",
    "earnings": "earnings",
    "rbi_monetary_policy": "economy_monetary",
    "gov_finance": "economy_fiscal",
    "banking": "finance",
    "ipo": "ipo",
    "mergers_acquisitions": "mergers_and_acquisitions",
    "mutual_funds": "finance",
    "commodities_currency": "energy_transportation",
    "regulatory": "finance",
    "macro_economy": "economy_macro",
    "startups_funding": "finance",
    "taxation_policy": "economy_fiscal",
    "psu_disinvestment": "economy_fiscal",
    "sector_news": "technology,real_estate,retail_wholesale,manufacturing",
    "global_markets": "financial_markets"
}

def fetch_alphavantage_news(category="equity_markets", tickers=None, limit=25):
    """
    Fetch news from Alpha Vantage based on category topics mapping.
    """
    if not ALPHAVANTAGE_KEY:
        logger.warning("ALPHAVANTAGE_API_KEY is missing. Skipping Alpha Vantage news ingestion.")
        return []

    url = "https://www.alphavantage.co/query"
    topic = ALPHAVANTAGE_CATEGORY_TOPICS.get(category, "financial_markets")
    
    params = {
        "function": "NEWS_SENTIMENT",
        "apikey": ALPHAVAGE_KEY,
        "topics": topic,
        "limit": limit
    }
    if tickers:
        params["tickers"] = tickers
        
    try:
        resp = safe_get(url, params=params)
        feed = resp.json().get("feed", [])
        return [
            {
                "title": a["title"],
                "summary": a.get("summary", ""),
                "url": a["url"],
                "source": a.get("source"),
                "published_at": a.get("time_published"),
                "category": category,
                "sentiment": a.get("overall_sentiment_label")
            }
            for a in feed
        ]
    except Exception as e:
        logger.error(f"Failed to fetch news from Alpha Vantage for category '{category}': {e}")
        return []
