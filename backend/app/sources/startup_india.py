import re
import hashlib
from datetime import datetime
from bs4 import BeautifulSoup
from backend.app.sources.base import SourceConnector, StandardizedArticle

from backend.app.config import settings

class StartupIndiaConnector(SourceConnector):
    def fetch(self) -> list[StandardizedArticle]:
        url = self.feed_url or self.url
        if not url:
            return []
            
        html = self._fetch_with_retry(url)
        articles = []
        if html:
            articles = self.parse_html(html)
            
        if (not html or not articles) and settings.ENVIRONMENT == "development":
            print("No articles parsed from live Startup India feed. Falling back to development offline fixture data...")
            try:
                import os
                fixture_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "tests", "fixtures", "startup_india.html"))
                with open(fixture_path, "r", encoding="utf-8") as f:
                    html = f.read()
                articles = self.parse_html(html)
            except Exception as ex:
                print(f"Failed to load Startup India development fixture: {ex}")
                
        return articles

    def parse_html(self, html_text: str) -> list[StandardizedArticle]:
        soup = BeautifulSoup(html_text, 'html.parser')
        articles = []
        
        items = soup.find_all("div", class_="news-feed-item")
        if not items:
            items = soup.find_all("div")
            
        for item in items:
            title_tag = item.find(re.compile(r'(h4|h3|h2|h1|span|a)'), class_=re.compile(r'(feed-title|title|link)')) or item.find("h4")
            desc_tag = item.find("p", class_=re.compile(r'(feed-description|description|summary)')) or item.find("p")
            date_tag = item.find("span", class_=re.compile(r'(feed-date|date)'))
            link_tag = item.find("span", class_=re.compile(r'(feed-link|link)')) or item.find("a")
            
            if not title_tag or not desc_tag:
                continue
                
            title = title_tag.get_text(strip=True)
            description = desc_tag.get_text(strip=True)
            date_str = date_tag.get_text(strip=True) if date_tag else ""
            
            published_at = None
            for fmt in ("%d-%b-%Y", "%d-%m-%Y", "%Y-%m-%d"):
                try:
                    published_at = datetime.strptime(date_str, fmt)
                    break
                except ValueError:
                    pass
            if not published_at:
                published_at = datetime.utcnow()
                
            url_str = self.url
            if link_tag:
                if link_tag.name == "a":
                    url_str = link_tag.get("href") or self.url
                else:
                    a_tag = link_tag.find("a")
                    if a_tag:
                        url_str = a_tag.get("href") or self.url
                        
            content_hash_source = f"STARTUP_INDIA_{title}_{date_str}"
            content_hash = hashlib.sha256(content_hash_source.encode('utf-8')).hexdigest()
            
            try:
                article = StandardizedArticle(
                    title=f"[Startup India] {title}",
                    description=description,
                    content=description,
                    url=url_str,
                    canonical_url=url_str,
                    source_id=self.source_id,
                    source_name=self.name,
                    published_at=published_at,
                    region=self.region,
                    country=self.country,
                    source_type=self.source_type,
                    language=self.language,
                    content_hash=content_hash,
                    article_type="news"
                )
                articles.append(article)
            except Exception as e:
                print(f"Validation error standardizing Startup India release: {e}")
                
        return articles
