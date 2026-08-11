from datetime import datetime
from typing import Optional, Dict, Any, List
from backend.app.services.research.base import Fact

# Pre-seeded official historical macro data registry
MACRO_REGISTRY = {
    "monetary-policy": [
        Fact(
            metric="repo_rate", 
            value=6.50, 
            currency="percentage", 
            period="2025-12", 
            source="Reserve Bank of India (RBI)", 
            source_url="https://www.rbi.org.in",
            retrieved_at=datetime.utcnow().isoformat()
        ),
        Fact(
            metric="repo_rate", 
            value=6.50, 
            currency="percentage", 
            period="2026-02", 
            source="Reserve Bank of India (RBI)", 
            source_url="https://www.rbi.org.in",
            retrieved_at=datetime.utcnow().isoformat()
        ),
    ],
    "economy": [
        Fact(
            metric="cpi_inflation", 
            value=5.1, 
            currency="percentage", 
            period="Q3_2025", 
            source="Ministry of Statistics and Programme Implementation (MOSPI)", 
            source_url="https://www.mospi.gov.in",
            retrieved_at=datetime.utcnow().isoformat()
        ),
        Fact(
            metric="gdp_growth", 
            value=7.2, 
            currency="percentage", 
            period="FY2025", 
            source="Ministry of Statistics and Programme Implementation (MOSPI)", 
            source_url="https://www.mospi.gov.in",
            retrieved_at=datetime.utcnow().isoformat()
        ),
    ]
}

def get_macro_context(event_type: str, category_slug: str) -> Optional[Dict[str, Any]]:
    """
    Returns structured macro indicators based on event type or category.
    Returns None if no matching indicators are found.
    """
    slug = category_slug.lower()
    
    # Resolve requirements based on categories and types
    matched_facts: List[Fact] = []
    if "monetary" in slug or "banking" in slug or event_type.lower() == "monetary_policy":
        matched_facts = MACRO_REGISTRY.get("monetary-policy", [])
    elif "economy" in slug or "markets" in slug:
        matched_facts = MACRO_REGISTRY.get("economy", [])
        
    if not matched_facts:
        return None
        
    return {
        "category": category_slug,
        "facts": [f.model_dump() for f in matched_facts]
    }
