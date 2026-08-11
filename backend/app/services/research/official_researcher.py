from typing import Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session
import sqlalchemy as sa

from backend.app.db.models import Article, Event, Source, Company
from backend.app.services.research.sec_data import fetch_sec_xbrl_facts

def get_official_evidence(db: Session, event_id: int) -> Dict[str, Any]:
    """
    Official Source Researcher Node:
    Gathers regulatory filings, exchange disclosures, and official announcements.
    If the event is associated with a company having a CIK, it pulls SEC EDGAR details.
    Does not use an LLM (deterministic).
    """
    try:
        event = db.query(Event).filter_by(id=event_id).first()
        if not event:
            return {
                "status": "unavailable",
                "source": "OfficialSources",
                "reason": f"Event {event_id} not found",
                "data_freshness": "stale",
                "data": []
            }

        official_articles = []
        sec_facts = []

        # 1. Fetch SEC Edgar facts if company CIK is registered
        if event.company_id:
            company = db.query(Company).filter_by(id=event.company_id).first()
            if company and company.sec_cik:
                facts = fetch_sec_xbrl_facts(company.sec_cik, company.name)
                sec_facts = [
                    {
                        "metric": f.metric,
                        "value": f.value,
                        "currency": f.currency,
                        "period": f.period,
                        "source": f.source,
                        "source_url": f.source_url,
                        "retrieved_at": f.retrieved_at
                    } for f in facts
                ]

        # 2. Get official articles associated with this event from regulatory/exchange/government sources
        articles = db.query(Article).join(Source).filter(
            Article.event_id == event_id,
            sa.or_(
                Source.source_type == "official",
                Source.source_type == "exchanges",
                Source.source_type == "government"
            )
        ).all()

        for art in articles:
            official_articles.append({
                "id": art.id,
                "title": art.title,
                "url": art.url,
                "source_name": art.source.name,
                "source_type": art.source.source_type,
                "published_at": art.published_at.isoformat() if art.published_at else None,
                "attachment_url": art.attachment_url,
                "document_type": art.document_type
            })

        data = {
            "sec_disclosures": sec_facts,
            "regulatory_articles": official_articles
        }

        # If both are empty, status is "partial" or "success" with empty data
        status = "success"
        if not sec_facts and not official_articles:
            status = "partial"

        return {
            "status": status,
            "source": "OfficialSources",
            "reason": None,
            "data_freshness": "fresh",
            "data": data
        }

    except Exception as e:
        return {
            "status": "unavailable",
            "source": "OfficialSources",
            "reason": str(e),
            "data_freshness": "stale",
            "data": []
        }
