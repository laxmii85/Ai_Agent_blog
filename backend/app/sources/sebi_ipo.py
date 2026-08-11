import hashlib
from datetime import datetime
from bs4 import BeautifulSoup
from backend.app.config import settings
from backend.app.sources.base import SourceConnector, StandardizedArticle

class SEBIIpoConnector(SourceConnector):
    def fetch(self) -> list[StandardizedArticle]:
        url = self.feed_url or self.url
        if not url:
            return []
            
        html = self._fetch_with_retry(url)
        articles = []
        if html:
            articles = self.parse_html(html)
            
        if (not html or not articles) and settings.ENVIRONMENT == "development":
            print("No articles parsed from live SEBI IPO documents. Falling back to development offline fixture data...")
            try:
                import os
                fixture_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "tests", "fixtures", "sebi_ipo.html"))
                with open(fixture_path, "r", encoding="utf-8") as f:
                    html = f.read()
                articles = self.parse_html(html)
            except Exception as ex:
                print(f"Failed to load SEBI IPO development fixture: {ex}")
                
        return articles

    def parse_html(self, html_text: str) -> list[StandardizedArticle]:
        soup = BeautifulSoup(html_text, 'html.parser')
        articles = []
        
        rows = soup.find_all("div", class_="ipo-row")
        if not rows:
            rows = soup.find_all("div")
            
        for row in rows:
            issuer_tag = row.find("span", class_="issuer")
            type_tag = row.find("span", class_="doc-type")
            date_tag = row.find("span", class_="filing-date")
            title_tag = row.find("span", class_="doc-title")
            link_tag = row.find("span", class_="doc-link")
            
            if not issuer_tag or not type_tag or not title_tag:
                continue
                
            issuer = issuer_tag.get_text(strip=True)
            doc_type = type_tag.get_text(strip=True).upper() # DRHP, RHP, Prospectus
            title = title_tag.get_text(strip=True)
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
                
            attachment_url = None
            if link_tag:
                a_tag = link_tag.find("a")
                if a_tag:
                    attachment_url = a_tag.get("href")
                    
            url_str = self.url
            content_hash_source = f"SEBI_IPO_{issuer}_{doc_type}_{date_str}"
            content_hash = hashlib.sha256(content_hash_source.encode('utf-8')).hexdigest()
            
            try:
                article = StandardizedArticle(
                    title=f"[IPO Filings] {issuer} - {doc_type}: {title}",
                    description=title,
                    content=title,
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
                    company_name=issuer,
                    document_type=doc_type,
                    article_type="regulatory_filing",
                    attachment_url=attachment_url
                )
                articles.append(article)
            except Exception as e:
                print(f"Validation error standardizing SEBI IPO: {e}")
                
        return articles
