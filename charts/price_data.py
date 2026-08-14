# charts/price_data.py
import yfinance as yf
import logging

logger = logging.getLogger("FinanceNewsAgent.PriceData")

# Expanded map of common Indian stock tickers and indices
NSE_TICKER_MAP = {
    "RELIANCE": "RELIANCE.NS",
    "RIL": "RELIANCE.NS",
    "TCS": "TCS.NS",
    "HDFC BANK": "HDFCBANK.NS",
    "HDFCBANK": "HDFCBANK.NS",
    "INFOSYS": "INFY.NS",
    "INFY": "INFY.NS",
    "ICICI BANK": "ICICIBANK.NS",
    "ICICIBANK": "ICICIBANK.NS",
    "SBI": "SBIN.NS",
    "SBIN": "SBIN.NS",
    "STATE BANK OF INDIA": "SBIN.NS",
    "SENSEX": "^BSESN",
    "BSE SENSEX": "^BSESN",
    "NIFTY": "^NSEI",
    "NIFTY 50": "^NSEI",
    "TATA MOTORS": "TATAMOTORS.NS",
    "TATAMOTORS": "TATAMOTORS.NS",
    "BHARTI AIRTEL": "BHARTIARTL.NS",
    "AIRTEL": "BHARTIARTL.NS",
    "ITC": "ITC.NS",
    "L&T": "LT.NS",
    "LT": "LT.NS",
    "LARSEN & TOUBRO": "LT.NS",
    "HINDUSTAN UNILEVER": "HINDUNILVR.NS",
    "HUL": "HINDUNILVR.NS",
    "WIPRO": "WIPRO.NS",
    "AXIS BANK": "AXISBANK.NS",
    "AXISBANK": "AXISBANK.NS",
    "LIC": "LICI.NS",
    "ADANI ENTERPRISES": "ADANIENT.NS",
    "MARUTI": "MARUTI.NS",
    "KOTAK BANK": "KOTAKBANK.NS",
    "BAJAJ FINANCE": "BAJFINANCE.NS"
}

def get_price_history(entity_name_or_symbol, period="3mo"):
    """
    Fetch historical stock data using yfinance.
    Tries to map the entity name to a .NS (NSE) or .BO (BSE) symbol.
    """
    if not entity_name_or_symbol:
        return None

    name_upper = entity_name_or_symbol.upper().strip()
    symbol = NSE_TICKER_MAP.get(name_upper, entity_name_or_symbol)
    
    # Standardise ticker format for Indian stock indices/equities if needed
    if not symbol.startswith("^") and not symbol.endswith(".NS") and not symbol.endswith(".BO") and len(symbol) <= 10:
        # If it doesn't look like a standard global ticker, assume NSE
        symbol = f"{symbol}.NS"
        
    logger.info(f"Fetching historical price for '{entity_name_or_symbol}' mapped to symbol '{symbol}' over period '{period}'...")
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period=period)
        if hist.empty:
            # Try to fall back to exact user string as ticker
            logger.warning(f"Ticker history for '{symbol}' was empty. Trying exact string '{entity_name_or_symbol}'...")
            hist = yf.Ticker(entity_name_or_symbol).history(period=period)
            
        if hist.empty:
            logger.error(f"No price history found for symbol '{symbol}' or '{entity_name_or_symbol}'.")
            return None
            
        return hist
    except Exception as e:
        logger.error(f"Error fetching data from yfinance for '{entity_name_or_symbol}': {e}")
        return None
