# images/query_map.py
import re

CATEGORY_IMAGE_QUERIES = {
    "equity_markets":      "stock market trading floor",
    "earnings":            "business finance growth chart",
    "rbi_monetary_policy": "central bank building architecture",
    "gov_finance":         "indian parliament building finance",
    "banking":             "bank building modern finance",
    "ipo":                 "stock exchange bell ceremony",
    "mergers_acquisitions":"business handshake corporate deal",
    "mutual_funds":        "investment portfolio finance planning",
    "commodities_currency":"gold bars currency exchange",
    "regulatory":          "law gavel finance regulation",
    "macro_economy":       "city skyline economy india",
    "sector_it":           "technology office india software",
    "sector_auto":         "automobile manufacturing factory",
    "sector_pharma":       "pharmaceutical laboratory research",
    "sector_realty":       "real estate construction skyline india",
    "sector_energy":       "renewable energy solar power india",
    "startups_funding":    "startup office team india",
    "global_markets":      "wall street new york stock exchange",
    "taxation_policy":     "tax documents calculator finance",
    "psu_disinvestment":   "indian government building finance",
}

DEFAULT_QUERY = "indian stock market finance"

def get_image_query(category: str) -> str:
    return CATEGORY_IMAGE_QUERIES.get(category, DEFAULT_QUERY)

def classify_article_category(title: str, summary: str = "") -> str:
    """
    Classifies a financial article into one of the query map categories based on keywords.
    """
    text = f"{title} {summary or ''}".lower()
    
    # 1. RBI / Monetary policy
    if any(k in text for k in ["rbi", "repo rate", "monetary policy", "central bank", "shaktikanta"]):
        return "rbi_monetary_policy"
        
    # 2. IPOs / Listings
    if any(k in text for k in ["ipo", "listing", "post-listing", "market debut", "initial public"]):
        return "ipo"
        
    # 3. Mutual Funds
    if any(k in text for k in ["mutual fund", " mf ", " mfs ", "sip ", "systematic investment"]):
        return "mutual_funds"
        
    # 4. Earnings / Profits
    if any(k in text for k in ["earnings", "net profit", "revenue", "quarterly", "q1", "q2", "q3", "q4", "profit jumps", "loss widens"]):
        return "earnings"
        
    # 5. Mergers & Acquisitions
    if any(k in text for k in ["merger", "acquisition", "takeover", "buyout", "acquires", "merged"]):
        return "mergers_acquisitions"
        
    # 6. Taxation
    if any(k in text for k in ["gst", "taxation", "income tax", "customs duty", "tax cut"]):
        return "taxation_policy"
        
    # 7. Commodities & Gold
    if any(k in text for k in ["gold", "silver", "commodity", "forex", "rupee value", "rupee falls", "crude oil"]):
        return "commodities_currency"
        
    # 8. Startups & Funding
    if any(k in text for k in ["startup", "unicorn", "funding round", "venture capital", "seed round", "birla-promoted"]):
        return "startups_funding"
        
    # 9. Regulators
    if any(k in text for k in ["sebi", "sec ", "regulator", "antitrust", "cci ", "penalty"]):
        return "regulatory"
        
    # 10. Sectors
    if any(k in text for k in ["tcs", "infosys", "wipro", "hcl", "tech mahindra", "software", "it services"]):
        return "sector_it"
    if any(k in text for k in ["tata motors", "maruti", "mahindra", "hyundai", "automotive", "auto sales"]):
        return "sector_auto"
    if any(k in text for k in ["pharma", "laboratory", "drugmaker", "sun pharma", "cipla", "dr reddy"]):
        return "sector_pharma"
    if any(k in text for k in ["real estate", "realty", "dlf", "godrej prop", "commercial space"]):
        return "sector_realty"
    if any(k in text for k in ["solar", "wind power", "adani green", "ntpc", "coal ", "power sector", "oil ref"]):
        return "sector_energy"
        
    # 11. Government / PSU
    if any(k in text for k in ["disinvestment", "psu", "government-owned", "lic ", "sbi ", "public sector"]):
        return "psu_disinvestment"
    if any(k in text for k in ["budget", "fiscal policy", "nirmala sitharaman", "government spending"]):
        return "gov_finance"
        
    # 12. Banking
    if any(k in text for k in ["bank", "deposits", "lending", "credit growth", "hdfc", "icici", "axis"]):
        return "banking"
        
    # 13. Global
    if any(k in text for k in ["global market", "wall street", "nasdaq", "dow jones", "european shares", "stoxx", "us fed"]):
        return "global_markets"
        
    # 14. Macro economy
    if any(k in text for k in ["gdp", "inflation", "cpi", "fiscal deficit", "economic growth"]):
        return "macro_economy"
        
    return "equity_markets"
