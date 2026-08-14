# images/unsplash_client.py
import os
import json
import time
import logging
from config import UNSPLASH_ACCESS_KEY
from utils import safe_get

logger = logging.getLogger("FinanceNewsAgent.Unsplash")
CACHE_FILE = "images/cache.json"

# High-quality direct public Unsplash image links for finance topics as zero-dependency fallback
FINANCE_FALLBACK_IMAGES = {
    "market": {
        "url": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?q=80&w=800&auto=format&fit=crop",
        "alt": "Sleek stock market candle chart on a screen",
        "credit": "Photo by Maxim Hopman on Unsplash"
    },
    "banking": {
        "url": "https://images.unsplash.com/photo-1501167786227-4cba60f6d58f?q=80&w=800&auto=format&fit=crop",
        "alt": "Modern bank building exterior",
        "credit": "Photo by Eduardo Soares on Unsplash"
    },
    "money": {
        "url": "https://images.unsplash.com/photo-1526304640581-d334cdbbf45e?q=80&w=800&auto=format&fit=crop",
        "alt": "Stacks of notes representing currency reserves",
        "credit": "Photo by Sharon McCutcheon on Unsplash"
    },
    "business": {
        "url": "https://images.unsplash.com/photo-1454165804606-c3d57bc86b40?q=80&w=800&auto=format&fit=crop",
        "alt": "Business analytics team analysis",
        "credit": "Photo by Campaign Creators on Unsplash"
    },
    "growth": {
        "url": "https://images.unsplash.com/photo-1590283603385-17ffb3a7f29f?q=80&w=800&auto=format&fit=crop",
        "alt": "Stock chart displaying positive upward growth trend",
        "credit": "Photo by Chris Liverani on Unsplash"
    },
    "default": {
        "url": "https://images.unsplash.com/photo-1460925895917-afdab827c52f?q=80&w=800&auto=format&fit=crop",
        "alt": "Financial graphs and charts on desk",
        "credit": "Photo by Lukas Blazek on Unsplash"
    }
}

def load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_cache(cache):
    try:
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save Unsplash cache: {e}")

def get_fallback_image(query):
    query_lower = query.lower()
    if "rbi" in query_lower or "bank" in query_lower or "deposit" in query_lower or "banking" in query_lower:
        return FINANCE_FALLBACK_IMAGES["banking"]
    elif "nifty" in query_lower or "sensex" in query_lower or "stock" in query_lower or "share" in query_lower or "market" in query_lower:
        return FINANCE_FALLBACK_IMAGES["market"]
    elif "profit" in query_lower or "earnings" in query_lower or "climb" in query_lower or "growth" in query_lower:
        return FINANCE_FALLBACK_IMAGES["growth"]
    elif "rupee" in query_lower or "currency" in query_lower or "gold" in query_lower or "money" in query_lower:
        return FINANCE_FALLBACK_IMAGES["money"]
    elif "deal" in query_lower or "contract" in query_lower or "policy" in query_lower or "business" in query_lower:
        return FINANCE_FALLBACK_IMAGES["business"]
    return FINANCE_FALLBACK_IMAGES["default"]

def get_blog_image(query, category="default", orientation="landscape"):
    """
    Search Unsplash for a high-quality stock photo, using a category-based cache
    to limit API requests to once every 24 hours per category.
    """
    # Try load from cache first
    cache = load_cache()
    if category in cache:
        entry = cache[category]
        # Check if cache is fresh (less than 24 hours / 86400 seconds)
        if time.time() - entry.get("timestamp", 0) < 86400:
            logger.info(f"Using cached Unsplash image for category '{category}'")
            return entry["result"]

    # Cache missed or expired - query Unsplash
    image_result = None
    if not UNSPLASH_ACCESS_KEY:
        logger.info(f"UNSPLASH_ACCESS_KEY is missing. Using matching finance fallback image for '{query}'...")
        image_result = get_fallback_image(query)
    else:
        url = "https://api.unsplash.com/search/photos"
        params = {
            "query": query, 
            "per_page": 1, 
            "orientation": orientation
        }
        headers = {
            "Authorization": f"Client-ID {UNSPLASH_ACCESS_KEY}"
        }
        
        try:
            resp = safe_get(url, params=params, headers=headers, timeout=10)
            results = resp.json().get("results", [])
            if not results:
                logger.warning(f"No Unsplash photos found for query '{query}'. Using fallback.")
                image_result = get_fallback_image(query)
            else:
                photo = results[0]
                image_result = {
                    "url": photo["urls"]["regular"], 
                    "alt": photo.get("alt_description") or query,
                    "credit": f"Photo by {photo['user']['name']} on Unsplash"
                }
        except Exception as e:
            logger.error(f"Unsplash API call failed: {e}. Falling back to pre-seeded assets.")
            image_result = get_fallback_image(query)

    # Save the result to cache
    cache[category] = {
        "result": image_result,
        "timestamp": time.time()
    }
    save_cache(cache)
    
    return image_result
