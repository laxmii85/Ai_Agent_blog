# ingestion/marketaux_client.py
import logging
from config import MARKETAUX_TOKEN
from utils import safe_get

logger = logging.getLogger("FinanceNewsAgent.Marketaux")

MARKETAUX_CATEGORY_FILTERS = {
    "equity_markets": {"search": "Sensex OR Nifty OR stock market India", "entity_types": "equity,index"},
    "earnings": {"search": "quarterly results OR earnings India", "entity_types": "equity"},
    "rbi_monetary_policy": {"search": "RBI OR repo rate OR monetary policy", "industries": "Financial Services"},
    "gov_finance": {"search": "Union Budget OR fiscal deficit OR disinvestment"},
    "banking": {"search": "NPA OR bank credit growth OR NBFC", "industries": "Financial Services", "entity_types": "equity"},
    "ipo": {"search": "IPO India OR public offering", "entity_types": "equity"},
    "mergers_acquisitions": {"search": "merger OR acquisition OR stake sale India", "entity_types": "equity"},
    "mutual_funds": {"search": "mutual fund India OR SIP", "entity_types": "mutualfund"},
    "commodities_currency": {"search": "gold price India OR crude oil OR USD INR", "entity_types": "commodity,currency"},
    "regulatory": {"search": "SEBI OR MCA order OR CCI ruling"},
    "macro_economy": {"search": "India GDP OR CPI inflation OR forex reserves"},
    "startups_funding": {"search": "startup funding India OR venture capital", "entity_types": "equity"},
    "taxation_policy": {"search": "GST OR taxation India OR income tax"},
    "psu_disinvestment": {"search": "disinvestment OR PSU India OR government company"},
    "sector_news": {"search": "IT sector OR Auto sector OR pharmaceutical India OR FMCG"},
    "global_markets": {"search": "US Fed OR global markets OR inflation US"},
}

def fetch_marketaux_news(category="equity_markets", limit=10, language="en"):
    """
    Fetch news from Marketaux filtered by category queries and parameters.
    """
    if not MARKETAUX_TOKEN:
        logger.warning("MARKETAUX_API_TOKEN is missing. Skipping Marketaux news ingestion.")
        return []

    url = "https://api.marketaux.com/v1/news/all"
    
    # Resolve category filter
    filters = MARKETAUX_CATEGORY_FILTERS.get(category, MARKETAUX_CATEGORY_FILTERS["equity_markets"])
    
    params = {
        "api_token": MARKETAUX_TOKEN,
        "search": filters["search"],
        "language": language,
        "countries": "in",
        "limit": min(limit, 25),
        "sort": "published_desc",
    }
    
    # Inject optional parameters
    if "entity_types" in filters:
        params["entity_types"] = filters["entity_types"]
    if "industries" in filters:
        params["industries"] = filters["industries"]
        
    try:
        resp = safe_get(url, params=params)
        data = resp.json().get("data", [])
        return [
            {
                "title": a["title"],
                "summary": a.get("description") or a.get("snippet", ""),
                "url": a["url"],
                "source": a.get("source"),
                "published_at": a.get("published_at"),
                "category": category,
                "entities": [e.get("name") for e in a.get("entities", [])]
            }
            for a in data
        ]
    except Exception as e:
        logger.error(f"Failed to fetch news from Marketaux for category '{category}': {e}")
        return []
