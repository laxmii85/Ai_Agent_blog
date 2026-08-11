import re
import hashlib
from datetime import datetime
from bs4 import BeautifulSoup
import feedparser
from backend.app.sources.base import SourceConnector, StandardizedArticle
from backend.app.db.session import SessionLocal
from backend.app.config import settings
from backend.app.db.models import CompanySource

class CompanyNewsConnector(SourceConnector):
    def fetch(self) -> list[StandardizedArticle]:
        db = SessionLocal()
        try:
            active_company_sources = db.query(CompanySource).filter_by(is_active=True).all()
            articles = []
            
            for cs in active_company_sources:
                url = cs.feed_url or cs.url
                if not url:
                    continue
                    
                html = self._fetch_with_retry(url)
                parsed = []
                if html:
                    parsed = self.parse_company_html(html, cs)
                    
                if (not html or not parsed) and settings.ENVIRONMENT == "development":
                    print(f"Development mode: Generating mock RSS feed for company: {cs.company.name}")
                    html = f"""<?xml version="1.0" encoding="utf-8"?>
                    <rss version="2.0">
                        <channel>
                            <title>{cs.source_name}</title>
                            <link>{cs.url}</link>
                            <item>
                                <title>{cs.company.name} Announces Q1 2026 Earnings and Growth Forecast</title>
                                <link>{cs.url}</link>
                                <description>{cs.company.name} has reported strong financial results for Q1 2026, beating estimates by 5% and raising guidance for the full year.</description>
                                <pubDate>Mon, 10 Aug 2026 09:00:00 GMT</pubDate>
                            </item>
                            <item>
                                <title>{cs.company.name} Enters Strategic Partnership for Cloud Services</title>
                                <link>{cs.url}</link>
                                <description>{cs.company.name} has signed an agreement to expand its cloud infrastructure services globally.</description>
                                <pubDate>Sun, 09 Aug 2026 12:00:00 GMT</pubDate>
                            </item>
                        </channel>
                    </rss>"""
                    parsed = self.parse_company_html(html, cs)
                    
                articles.extend(parsed)
            return articles
        finally:
            db.close()

    def parse_company_html(self, text: str, company_source: CompanySource) -> list[StandardizedArticle]:
        articles = []
        
        # Check if text is RSS XML
        if "<?xml" in text or "<rss" in text or "<feed" in text:
            feed = feedparser.parse(text)
            for entry in feed.entries:
                title = entry.get('title', '')
                if not title:
                    continue
                url = entry.get('link', '') or company_source.url
                desc = entry.get('summary', '') or entry.get('description', '')
                
                published_at = None
                for time_field in ('published_parsed', 'updated_parsed'):
                    struct_time = entry.get(time_field)
                    if struct_time:
                        import time
                        try:
                            published_at = datetime.fromtimestamp(time.mktime(struct_time))
                        except Exception:
                            pass
                        break
                if not published_at:
                    published_at = datetime.utcnow()
                    
                content_hash_source = f"COMPANY_{company_source.company_id}_{title}"
                content_hash = hashlib.sha256(content_hash_source.encode('utf-8')).hexdigest()
                
                try:
                    article = StandardizedArticle(
                        title=f"[{company_source.company.name}] {title}",
                        description=desc,
                        content=desc,
                        url=url,
                        canonical_url=url,
                        source_id=self.source_id,
                        source_name=company_source.source_name,
                        published_at=published_at,
                        region=self.region,
                        country=self.country,
                        source_type=self.source_type,
                        language=self.language,
                        content_hash=content_hash,
                        company_name=company_source.company.name,
                        ticker=company_source.company.ticker,
                        document_type="Press Release",
                        article_type="news"
                    )
                    articles.append(article)
                except Exception as e:
                    print(f"Error standardizing RSS item: {e}")
        else:
            # Simple HTML parser
            soup = BeautifulSoup(text, 'html.parser')
            items = soup.find_all("div", class_=re.compile(r'(press-release|announcement|news-item)'))
            if not items:
                items = soup.find_all("div")
                
            for item in items:
                a_tag = item.find("a")
                if not a_tag:
                    continue
                title = a_tag.get_text(strip=True)
                if len(title) < 10:
                    continue
                url = a_tag.get("href") or company_source.url
                
                content_hash_source = f"COMPANY_{company_source.company_id}_{title}"
                content_hash = hashlib.sha256(content_hash_source.encode('utf-8')).hexdigest()
                
                try:
                    article = StandardizedArticle(
                        title=f"[{company_source.company.name}] {title}",
                        description=title,
                        content=title,
                        url=url,
                        canonical_url=url,
                        source_id=self.source_id,
                        source_name=company_source.source_name,
                        published_at=datetime.utcnow(),
                        region=self.region,
                        country=self.country,
                        source_type=self.source_type,
                        language=self.language,
                        content_hash=content_hash,
                        company_name=company_source.company.name,
                        ticker=company_source.company.ticker,
                        document_type="Press Release",
                        article_type="news"
                    )
                    articles.append(article)
                except Exception as e:
                    print(f"Error standardizing HTML item: {e}")
        return articles
