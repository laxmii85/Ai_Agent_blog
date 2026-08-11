import os
from typing import Optional
from google import genai
from pydantic import BaseModel, Field
from backend.app.config import settings

class ArticleAnalysis(BaseModel):
    primary_category: str = Field(description="The primary category slug matching the db (e.g. 'ipo', 'banking', 'economy', 'indian-markets')")
    secondary_categories: list[str] = Field(default_factory=list, description="List of other category slugs that fit the article")
    companies: list[str] = Field(description="Company/Entity names mentioned (e.g. ['Apple', 'Reserve Bank of India'])")
    tickers: list[str] = Field(description="Stock tickers mentioned (e.g. ['AAPL', 'RELIANCE'])")
    event_type: str = Field(description="Specific event classification, e.g. 'ipo_subscription', 'earnings_announcement', 'monetary_policy_update'")
    market_impact_score: float = Field(description="Projected impact on financial markets (0.0 to 1.0)")
    novelty_score: float = Field(description="Novelty/uniqueness of the disclosure (0.0 to 1.0)")
    significance_score: float = Field(description="Overall financial significance (0.0 to 1.0)")
    classification_confidence: float = Field(description="Model confidence in category classification (0.0 to 1.0)")

# Initialize GenAI client
client = None
if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY not in ("mock_key", "your_gemini_api_key_here", ""):
    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
    except Exception as e:
        print(f"Error initializing google-genai client in llm_service: {e}")

def classify_article(title: str, description: Optional[str]) -> Optional[ArticleAnalysis]:
    """
    Calls the Gemini API to analyze the article and return structured classification data.
    Falls back to a local keyword-based rule classifier if GenAI client is not configured or fails.
    """
    desc = description or ""
    
    if not client:
        return _local_rule_based_classifier(title, desc)
        
    prompt = f"""
    Analyze the following financial news item and provide structured classification information.
    
    TITLE: {title}
    DESCRIPTION: {desc}
    
    Extract categories (primary and secondary), mentioned companies/entities, stock tickers, event type, 
    and evaluate scores for market impact, novelty, significance, and confidence.
    """
    
    try:
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ArticleAnalysis,
                temperature=0.1
            )
        )
        if response and response.text:
            return ArticleAnalysis.model_validate_json(response.text)
    except Exception as e:
        print(f"Error in Gemini classification: {e}. Falling back to rule-based classification.")
        
    return _local_rule_based_classifier(title, desc)

def _local_rule_based_classifier(title: str, description: str) -> ArticleAnalysis:
    """Fallback local keyword-based heuristic classifier."""
    primary_category = "economy"
    tickers = []
    companies = []
    
    title_lower = title.lower()
    desc_lower = description.lower()
    
    # Category heuristics
    if "ipo" in title_lower or "subscription" in title_lower or "listing" in title_lower:
        primary_category = "ipo"
    elif "bank" in title_lower or "rbi" in title_lower or "interest rate" in title_lower or "repo rate" in title_lower:
        primary_category = "banking"
    elif "earning" in title_lower or "profit" in title_lower or "revenue" in title_lower or "q3" in title_lower or "q4" in title_lower:
        primary_category = "earnings"
    elif "acquire" in title_lower or "merger" in title_lower or "acquisition" in title_lower or "m&a" in title_lower:
        primary_category = "m-and-a"
        
    # Company heuristics
    if "reliance" in title_lower or "reliance" in desc_lower:
        companies.append("Reliance Industries Limited")
        tickers.append("RELIANCE")
    if "hdfc" in title_lower or "hdfc" in desc_lower:
        companies.append("HDFC Bank Limited")
        tickers.append("HDFCBANK")
    if "apple" in title_lower or "apple" in desc_lower:
        companies.append("Apple Inc.")
        tickers.append("AAPL")
    if "microsoft" in title_lower or "microsoft" in desc_lower or "msft" in title_lower:
        companies.append("Microsoft Corporation")
        tickers.append("MSFT")
    if "tesla" in title_lower or "tesla" in desc_lower:
        companies.append("Tesla Inc.")
        tickers.append("TSLA")
        
    return ArticleAnalysis(
        primary_category=primary_category,
        secondary_categories=[],
        companies=companies,
        tickers=tickers,
        event_type="general_news",
        market_impact_score=0.5,
        novelty_score=0.5,
        significance_score=0.5,
        classification_confidence=0.9
    )
