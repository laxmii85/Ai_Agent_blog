from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

class MarketDataProvider(ABC):
    @abstractmethod
    def get_stock_history(self, ticker: str, days: int = 30) -> Optional[Dict[str, Any]]:
        pass

class YFinanceProvider(MarketDataProvider):
    """
    Retrieves stock history using yfinance. 
    Returns None if the ticker doesn't exist, if internet is unavailable, 
    or if import fails (no fake data allowed in production).
    """
    def get_stock_history(self, ticker: str, days: int = 30) -> Optional[Dict[str, Any]]:
        try:
            import yfinance as yf
            
            t = yf.Ticker(ticker)
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            hist = t.history(start=start_date.strftime("%Y-%m-%d"), end=end_date.strftime("%Y-%m-%d"))
            if hist.empty:
                print(f"YFinance returned empty history for ticker: {ticker}")
                return None
                
            prices = []
            for date_val, row in hist.iterrows():
                prices.append({
                    "date": date_val.strftime("%Y-%m-%d"),
                    "open": round(float(row["Open"]), 2),
                    "high": round(float(row["High"]), 2),
                    "low": round(float(row["Low"]), 2),
                    "close": round(float(row["Close"]), 2),
                    "volume": int(row["Volume"])
                })
                
            first_close = float(hist.iloc[0]["Close"])
            last_close = float(hist.iloc[-1]["Close"])
            pct_change = round(((last_close - first_close) / first_close) * 100.0, 2)
            
            return {
                "ticker": ticker,
                "provider": "yfinance",
                "days": days,
                "percentage_change": pct_change,
                "prices": prices
            }
        except ImportError:
            print("yfinance is not installed or available. Skipping market lookup.")
            return None
        except Exception as e:
            print(f"Error fetching stock history for {ticker} from yfinance: {e}")
            return None
