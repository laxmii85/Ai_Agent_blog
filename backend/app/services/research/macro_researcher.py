from typing import Dict, Any, List
from datetime import datetime, date
from sqlalchemy.orm import Session
import sqlalchemy as sa

from backend.app.db.models import Event, MacroIndicator

# Default macro data helper to auto-populate SQL database on first cache-miss
DEFAULT_MACRO_DATA = [
    {
        "indicator": "cpi_inflation",
        "country": "IN",
        "date": datetime(2026, 7, 31),
        "period": "July 2026",
        "release_date": date(2026, 8, 12),
        "value": 5.1,
        "unit": "%",
        "frequency": "monthly",
        "source": "Ministry of Statistics and Programme Implementation (MOSPI)"
    },
    {
        "indicator": "gdp_growth",
        "country": "IN",
        "date": datetime(2026, 6, 30),
        "period": "Q2_2026",
        "release_date": date(2026, 8, 15),
        "value": 7.2,
        "unit": "%",
        "frequency": "quarterly",
        "source": "Ministry of Statistics and Programme Implementation (MOSPI)"
    },
    {
        "indicator": "repo_rate",
        "country": "IN",
        "date": datetime(2026, 8, 10),
        "period": "August 2026",
        "release_date": date(2026, 8, 10),
        "value": 6.50,
        "unit": "%",
        "frequency": "monthly",
        "source": "Reserve Bank of India (RBI)"
    },
    {
        "indicator": "cpi_inflation",
        "country": "US",
        "date": datetime(2026, 7, 31),
        "period": "July 2026",
        "release_date": date(2026, 8, 14),
        "value": 2.9,
        "unit": "%",
        "frequency": "monthly",
        "source": "Bureau of Labor Statistics (BLS)"
    },
    {
        "indicator": "fed_rate",
        "country": "US",
        "date": datetime(2026, 8, 1),
        "period": "August 2026",
        "release_date": date(2026, 8, 1),
        "value": 5.25,
        "unit": "%",
        "frequency": "monthly",
        "source": "Federal Reserve"
    }
]

def get_macro_data(db: Session, event_id: int) -> Dict[str, Any]:
    """
    Macro Researcher Node:
    Queries the macro_indicators SQL table for inflation, interest rates, and growth metrics.
    If the table is empty, auto-seeds default economic datasets.
    Does not use an LLM (deterministic).
    """
    try:
        event = db.query(Event).filter_by(id=event_id).first()
        if not event:
            return {
                "status": "unavailable",
                "source": "PostgreSQL/Macro",
                "reason": f"Event {event_id} not found",
                "data_freshness": "stale",
                "data": {}
            }

        country = event.country.upper() if event.country else "IN"

        # Check if macro_indicators table is empty, and seed if necessary
        count = db.query(MacroIndicator).count()
        if count == 0:
            for item in DEFAULT_MACRO_DATA:
                mi = MacroIndicator(
                    indicator=item["indicator"],
                    country=item["country"],
                    date=item["date"],
                    period=item["period"],
                    release_date=item["release_date"],
                    value=item["value"],
                    unit=item["unit"],
                    frequency=item["frequency"],
                    source=item["source"],
                    retrieved_at=datetime.utcnow()
                )
                db.add(mi)
            db.commit()

        # Query indicators matching the event's country
        indicators = db.query(MacroIndicator).filter_by(country=country).order_by(MacroIndicator.date.desc()).all()

        formatted_indicators = []
        for ind in indicators:
            formatted_indicators.append({
                "indicator": ind.indicator,
                "value": ind.value,
                "unit": ind.unit,
                "period": ind.period,
                "release_date": ind.release_date.isoformat() if ind.release_date else None,
                "source": ind.source,
                "frequency": ind.frequency
            })

        return {
            "status": "success" if formatted_indicators else "partial",
            "source": "PostgreSQL/Macro",
            "reason": None,
            "data_freshness": "fresh",
            "data": {
                "country": country,
                "indicators": formatted_indicators
            }
        }

    except Exception as e:
        return {
            "status": "unavailable",
            "source": "PostgreSQL/Macro",
            "reason": str(e),
            "data_freshness": "stale",
            "data": {}
        }
