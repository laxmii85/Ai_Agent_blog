from abc import ABC, abstractmethod
from backend.app.db.models import PublishedArticle

class Publisher(ABC):
    @abstractmethod
    def publish(self, article: PublishedArticle) -> str:
        """Publishes the article and returns the published URL."""
        pass

class WebsitePublisher(Publisher):
    def publish(self, article: PublishedArticle) -> str:
        """Simulates publishing to the public blog site."""
        print(f"WebsitePublisher: Article '{article.title}' published successfully.")
        return f"http://127.0.0.1:8000/published/{article.slug}"
