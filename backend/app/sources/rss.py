import hashlib
import time
from datetime import datetime
import feedparser
from backend.app.sources.base import SourceConnector, StandardizedArticle

class RSSSourceConnector(SourceConnector):
    def fetch(self) -> list[StandardizedArticle]:
        if not self.feed_url:
            return []
        
        try:
            # feedparser can parse directly from url
            feed = feedparser.parse(self.feed_url)
        except Exception as e:
            print(f"Error parsing RSS feed {self.feed_url}: {e}")
            return []
        
        articles = []
        for entry in feed.entries:
            title = entry.get('title', '')
            if not title:
                continue
            
            url = entry.get('link', '')
            if not url:
                continue
            
            description = entry.get('summary', '') or entry.get('description', '')
            
            # Parse publication time
            published_at = None
            for time_field in ('published_parsed', 'updated_parsed', 'created_parsed'):
                struct_time = entry.get(time_field)
                if struct_time:
                    try:
                        published_at = datetime.fromtimestamp(time.mktime(struct_time))
                    except Exception:
                        pass
                    break
            
            if not published_at:
                published_at = datetime.utcnow()
                
            # Content Hash
            content_hash_source = f"{title}_{url}"
            content_hash = hashlib.sha256(content_hash_source.encode('utf-8')).hexdigest()
            
            try:
                article = StandardizedArticle(
                    title=title,
                    description=description,
                    url=url,
                    canonical_url=url,
                    source_id=self.source_id,
                    source_name=self.name,
                    published_at=published_at,
                    region=self.region,
                    country=self.country,
                    source_type=self.source_type,
                    language=self.language,
                    content_hash=content_hash
                )
                articles.append(article)
            except Exception as e:
                print(f"Validation error standardizing RSS article from {self.name}: {e}")
                
        return articles
