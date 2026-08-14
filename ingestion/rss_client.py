# ingestion/rss_client.py
import feedparser
import logging
from bs4 import BeautifulSoup
from images.query_map import classify_article_category

logger = logging.getLogger("FinanceNewsAgent.RSS")

RSS_CATEGORY_FEEDS = {
    "equity_markets": [
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"
    ],
    "rbi_monetary_policy": [
        "https://economictimes.indiatimes.com/news/economy/rssfeeds/1373380680.cms",
        "https://www.rbi.org.in/pressreleases_rss.xml"
    ],
    "gov_finance": [
        "https://economictimes.indiatimes.com/news/economy/rssfeeds/1373380680.cms"
    ],
    "macro_economy": [
        "https://economictimes.indiatimes.com/news/economy/rssfeeds/1373380680.cms"
    ],
    "taxation_policy": [
        "https://economictimes.indiatimes.com/news/economy/rssfeeds/1373380680.cms"
    ],
    "mutual_funds": [
        "https://economictimes.indiatimes.com/wealth/rssfeeds/837555174.cms"
    ],
    "ipo": [
        "https://www.moneycontrol.com/rss/iponews.xml"
    ],
    "banking": [
        "https://economictimes.indiatimes.com/industry/banking/finance/banking/rssfeeds/13358319.cms"
    ],
    "default": [
        "https://www.business-standard.com/rss/finance-103.rss"
    ]
}

def clean_html(text):
    if not text:
        return ""
    try:
        soup = BeautifulSoup(text, "html.parser")
        return soup.get_text().strip()
    except Exception:
        return text

def fetch_rss_news(category="equity_markets", max_per_feed=15):
    """
    Fetch and parse RSS feeds. 
    1. If the category has dedicated feeds, parse them and tag all entries with the category.
    2. Otherwise, parse general feeds and filter entries by running the keyword classifier.
    """
    articles = []
    
    # Check if category has dedicated feeds, otherwise fall back to default general feed
    has_dedicated = category in RSS_CATEGORY_FEEDS
    feeds = RSS_CATEGORY_FEEDS.get(category, RSS_CATEGORY_FEEDS["default"])
    
    logger.info(f"Ingesting RSS for category '{category}' using feeds: {feeds}")
    
    for url in feeds:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:max_per_feed]:
                title = clean_html(entry.get("title"))
                summary = clean_html(entry.get("summary") or entry.get("description", ""))
                
                if not title:
                    continue
                    
                article_category = category
                
                # If using default general feed, classify dynamically and filter
                if not has_dedicated:
                    classified = classify_article_category(title, summary)
                    if classified != category:
                        # Skip if it doesn't match the category we are currently fetching
                        continue
                    article_category = classified
                    
                articles.append({
                    "title": title,
                    "summary": summary,
                    "url": entry.get("link"),
                    "source": f"RSS Feed ({category})" if has_dedicated else "RSS Feed (General)",
                    "published_at": entry.get("published") or entry.get("updated") or "",
                    "category": article_category
                })
        except Exception as e:
            logger.error(f"Failed to parse RSS feed {url} for category '{category}': {e}")
            
    logger.info(f"Fetched {len(articles)} RSS articles for category '{category}'.")
    return articles
