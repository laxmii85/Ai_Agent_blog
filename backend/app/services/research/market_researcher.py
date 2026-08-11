from typing import Dict, Any, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from backend.app.db.models import Event, Company, MarketPrice
from backend.app.services.research.market_data import YFinanceProvider
from backend.app.services.research.chart_service import format_market_chart_series

def get_market_data(db: Session, event_id: int) -> Dict[str, Any]:
    """
    Market Data Researcher Node:
    Determines stock ticker linked to the event.
    Caches historical prices in PostgreSQL to avoid duplicate external API lookups.
    If no ticker is linked, falls back to regional market index (e.g., ^NSEI for India, ^GSPC for US).
    Does not use an LLM (deterministic).
    """
    try:
        event = db.query(Event).filter_by(id=event_id).first()
        if not event:
            return {
                "status": "unavailable",
                "source": "YahooFinance/Cache",
                "reason": f"Event {event_id} not found",
                "data_freshness": "stale",
                "data": {}
            }

        # 1. Resolve Ticker
        ticker = None
        if event.company_id:
            company = db.query(Company).filter_by(id=event.company_id).first()
            if company and company.ticker:
                ticker = company.ticker.upper()

        # Fallback to Index if no company/ticker
        if not ticker:
            if event.region.upper() == "US":
                ticker = "^GSPC"  # S&P 500
            else:
                ticker = "^NSEI"  # Nifty 50

        # 2. Check local PostgreSQL cache
        cutoff_date = datetime.utcnow() - timedelta(days=30)
        cached_prices = db.query(MarketPrice).filter(
            MarketPrice.ticker == ticker,
            MarketPrice.date >= cutoff_date,
            MarketPrice.interval == "1d"
        ).order_by(MarketPrice.date.asc()).all()

        prices_list = []
        if len(cached_prices) >= 15:  # Cache hit: we have at least 15 active business days
            for cp in cached_prices:
                prices_list.append({
                    "date": cp.date.strftime("%Y-%m-%d"),
                    "open": cp.open_price,
                    "high": cp.high_price,
                    "low": cp.low_price,
                    "close": cp.close_price,
                    "volume": cp.volume
                })
            provider_source = "PostgreSQL Cache"
        else:
            # Cache miss: Fetch from yfinance
            provider = YFinanceProvider()
            # Fetch directly from yfinance via our helper
            res = provider.get_stock_history(ticker, days=30)
            
            if res and res.get("prices") is not None:
                prices_list = res["prices"]
                provider_source = "yfinance"
                
                # Cache results in PostgreSQL
                try:
                    for p in prices_list:
                        dt = datetime.strptime(p["date"], "%Y-%m-%d")
                        
                        # Check unique constraint first
                        exist = db.query(MarketPrice).filter_by(ticker=ticker, date=dt, interval="1d").first()
                        if not exist:
                            mp = MarketPrice(
                                ticker=ticker,
                                date=dt,
                                open_price=p["open"],
                                high_price=p.get("high", p["close"]),
                                low_price=p.get("low", p["close"]),
                                close_price=p["close"],
                                volume=p["volume"],
                                interval="1d",
                                currency="USD" if ticker == "^GSPC" else "INR",
                                source="yfinance"
                            )
                            db.add(mp)
                    db.commit()
                except Exception as cache_err:
                    db.rollback()
                    print(f"Error caching prices for {ticker}: {cache_err}")
            else:
                return {
                    "status": "unavailable",
                    "source": "YahooFinance/Cache",
                    "reason": "Yfinance provider returned empty prices",
                    "data_freshness": "stale",
                    "data": {}
                }

        # Calculate percentage change
        pct_change = 0.0
        if len(prices_list) >= 2:
            first_close = prices_list[0]["close"]
            last_close = prices_list[-1]["close"]
            pct_change = round(((last_close - first_close) / first_close) * 100.0, 2)

        data = {
            "ticker": ticker,
            "provider": provider_source,
            "percentage_change": pct_change,
            "prices": format_market_chart_series(prices_list)
        }

        return {
            "status": "success",
            "source": "YahooFinance/Cache",
            "reason": None,
            "data_freshness": "fresh",
            "data": data
        }

    except Exception as e:
        return {
            "status": "unavailable",
            "source": "YahooFinance/Cache",
            "reason": str(e),
            "data_freshness": "stale",
            "data": {}
        }
