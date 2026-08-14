# utils.py
import requests
import logging
from tenacity import retry, stop_after_attempt, wait_exponential

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("FinanceNewsAgent")

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True
)
def safe_get(url, params=None, headers=None, timeout=15):
    """
    Safely make a GET request with automatic exponential backoff retries.
    """
    resp = requests.get(url, params=params, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp

def get_mock_news():
    """
    Returns mock Indian finance articles if API keys are missing or requests fail.
    """
    return [
        {
            "title": "RBI Keeps Repo Rate Unchanged at 6.5% Citing Inflation Target Focus",
            "summary": "The Reserve Bank of India (RBI) Monetary Policy Committee (MPC) decided to keep the policy repo rate unchanged at 6.50% in its latest review, keeping its stance focused on 'withdrawal of accommodation' to align inflation with the 4% target.",
            "url": "https://www.rbi.org.in/pressreleases/rbi_policy_mock.html",
            "source": "RBI Press Releases",
            "published_at": "2026-08-14T10:00:00Z",
            "entities": ["RBI", "SENSEX", "NIFTY"]
        },
        {
            "title": "Reliance Industries Q1 Profit Climbs 8% to ₹17,500 Crore, Revenue Beats Estimates",
            "summary": "Reliance Industries Limited (RIL) reported an 8% increase in its consolidated net profit for the first quarter, driven by strong growth in its retail sector and digital services business (Jio). Oil-to-chemicals segment margins remained stable.",
            "url": "https://economictimes.indiatimes.com/markets/reliance_q1_mock.html",
            "source": "Economic Times Markets",
            "published_at": "2026-08-14T09:30:00Z",
            "entities": ["RELIANCE", "NIFTY 50"]
        },
        {
            "title": "Nifty 50 Crosses Historic 25,000 Mark Amid Strong Domestic Inflows",
            "summary": "India's benchmark stock index, Nifty 50, crossed the milestone 25,000 mark for the first time in intraday trading today. Strong domestic institutional investor (DII) inflows and steady corporate earnings growth boosted investor confidence.",
            "url": "https://www.moneycontrol.com/rss/nifty_milestone_mock.html",
            "source": "Moneycontrol Business",
            "published_at": "2026-08-14T11:15:00Z",
            "entities": ["NIFTY", "SENSEX", "SBI"]
        },
        {
            "title": "TCS Bags Mega $1.5 Billion Digital Transformation Deal with UK Insurance Firm",
            "summary": "Tata Consultancy Services (TCS) has signed a multi-year, $1.5 billion deal with a major UK insurance provider to manage and modernise their IT and core operations, boosting confidence in the Indian IT services sector.",
            "url": "https://www.livemint.com/rss/tcs_deal_mock.html",
            "source": "LiveMint Markets",
            "published_at": "2026-08-14T08:00:00Z",
            "entities": ["TCS", "INFOSYS"]
        },
        {
            "title": "HDFC Bank Reports Robust 12% Deposit Growth, Net Interest Income Beats Expectation",
            "summary": "HDFC Bank released its quarterly update showing a strong 12% growth in retail and corporate deposits year-over-year. The bank reported stable asset quality and healthy net interest margins following its merger.",
            "url": "https://www.business-standard.com/rss/hdfc_deposits_mock.html",
            "source": "Business Standard Finance",
            "published_at": "2026-08-14T07:45:00Z",
            "entities": ["HDFC BANK", "ICICI BANK"]
        }
    ]
