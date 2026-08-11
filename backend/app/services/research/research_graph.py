from typing import Dict, Any, List, TypedDict
from datetime import datetime
from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, START, END

from backend.app.db.models import Event, Article
from backend.app.services.research.base import ResearchPacket, Fact

# Import the 6 specialized researchers
from backend.app.services.research.historical_researcher import search_history
from backend.app.services.research.official_researcher import get_official_evidence
from backend.app.services.research.market_researcher import get_market_data
from backend.app.services.research.macro_researcher import get_macro_data
from backend.app.services.research.comparable_researcher import search_comparable_events
from backend.app.services.research.publication_memory import search_previous_publications

# Define ResearchState class representing the execution state
class ResearchState(TypedDict):
    event_id: int
    db_session: Session
    historical_results: Dict[str, Any]
    official_results: Dict[str, Any]
    market_results: Dict[str, Any]
    macro_results: Dict[str, Any]
    comparable_results: Dict[str, Any]
    publication_results: Dict[str, Any]
    compiled_packet: ResearchPacket

# Define parallel node functions
def node_historical(state: ResearchState) -> Dict[str, Any]:
    db = state["db_session"]
    res = search_history(db, state["event_id"])
    return {"historical_results": res}

def node_official(state: ResearchState) -> Dict[str, Any]:
    db = state["db_session"]
    res = get_official_evidence(db, state["event_id"])
    return {"official_results": res}

def node_market(state: ResearchState) -> Dict[str, Any]:
    db = state["db_session"]
    res = get_market_data(db, state["event_id"])
    return {"market_results": res}

def node_macro(state: ResearchState) -> Dict[str, Any]:
    db = state["db_session"]
    res = get_macro_data(db, state["event_id"])
    return {"macro_results": res}

def node_comparable(state: ResearchState) -> Dict[str, Any]:
    db = state["db_session"]
    res = search_comparable_events(db, state["event_id"])
    return {"comparable_results": res}

def node_publication(state: ResearchState) -> Dict[str, Any]:
    db = state["db_session"]
    res = search_previous_publications(db, state["event_id"])
    return {"publication_results": res}

def node_aggregator(state: ResearchState) -> Dict[str, Any]:
    """
    Aggregator node: compiles results from all parallel researchers
    into the unified ResearchPacket schema.
    """
    db = state["db_session"]
    event_id = state["event_id"]
    
    event = db.query(Event).filter_by(id=event_id).first()
    if not event:
        raise ValueError(f"Event with id {event_id} not found.")

    retrieved_time = datetime.utcnow().isoformat()
    data_gaps = []

    # 1. Event Metadata
    event_dict = {
        "id": event.id,
        "title": event.title,
        "event_type": event.event_type,
        "region": event.region,
        "latest_update_at": event.latest_update_at.isoformat() if event.latest_update_at else None
    }

    # 2. SQL Current Facts
    current_facts = []
    articles = db.query(Article).filter_by(event_id=event_id).all()
    for art in articles:
        source_name = art.source.name if art.source else "Unknown Source"
        period_str = str(art.published_at.date()) if art.published_at else retrieved_time[:10]
        
        if art.market_impact_score is not None:
            current_facts.append(Fact(
                metric="market_impact_score",
                value=art.market_impact_score,
                period=period_str,
                source=source_name,
                source_url=art.url,
                retrieved_at=retrieved_time
            ))
        if art.novelty_score is not None:
            current_facts.append(Fact(
                metric="novelty_score",
                value=art.novelty_score,
                period=period_str,
                source=source_name,
                source_url=art.url,
                retrieved_at=retrieved_time
            ))
        if art.significance_score is not None:
            current_facts.append(Fact(
                metric="significance_score",
                value=art.significance_score,
                period=period_str,
                source=source_name,
                source_url=art.url,
                retrieved_at=retrieved_time
            ))

    # 3. Sources
    sources_list = []
    for art in articles:
        if art.source:
            sources_list.append({
                "title": art.title,
                "name": art.source.name,
                "type": art.source.source_type,
                "trust_score": art.source.trust_score,
                "url": art.url,
                "published_at": art.published_at.isoformat() if art.published_at else None
            })

    # 4. Extract from historical node
    hist_envelope = state.get("historical_results")
    historical_events = []
    historical_articles = []
    if hist_envelope and hist_envelope["status"] == "success":
        historical_events = hist_envelope["data"].get("past_events", [])
        historical_articles = hist_envelope["data"].get("similar_articles", [])
    else:
        reason = hist_envelope.get("reason", "unavailable") if hist_envelope else "missing"
        data_gaps.append(f"Historical news lookup: {reason}")

    # 5. Extract from official disclosures node
    off_envelope = state.get("official_results")
    official_disclosures = []
    if off_envelope and off_envelope["status"] == "success":
        sec_facts = off_envelope["data"].get("sec_disclosures", [])
        for sf in sec_facts:
            official_disclosures.append(Fact(
                metric=sf["metric"],
                value=sf["value"],
                currency=sf["currency"],
                period=sf["period"],
                source=sf["source"],
                source_url=sf["source_url"],
                retrieved_at=sf["retrieved_at"]
            ))
        if not sec_facts and event.company_id:
            data_gaps.append("Official disclosures: SEC financial facts cache-miss.")
    else:
        reason = off_envelope.get("reason", "unavailable") if off_envelope else "missing"
        data_gaps.append(f"Official disclosures: {reason}")

    # 6. Extract Market Context
    mkt_envelope = state.get("market_results")
    market_context = None
    if mkt_envelope and mkt_envelope["status"] == "success":
        market_context = mkt_envelope["data"]
    else:
        reason = mkt_envelope.get("reason", "unavailable") if mkt_envelope else "missing"
        data_gaps.append(f"Market stock trend: {reason}")

    # 7. Extract Macro Context
    macro_envelope = state.get("macro_results")
    macro_context = None
    if macro_envelope and macro_envelope["status"] == "success":
        macro_context = {
            "category": event.event_type,
            "facts": [
                {
                    "metric": ind["indicator"],
                    "value": ind["value"],
                    "currency": "percentage",
                    "period": ind["period"],
                    "source": ind["source"],
                    "source_url": "https://www.rbi.org.in" if ind["source"] == "RBI" else "https://www.mospi.gov.in",
                    "retrieved_at": retrieved_time
                } for ind in macro_envelope["data"].get("indicators", [])
            ]
        }
    else:
        reason = macro_envelope.get("reason", "unavailable") if macro_envelope else "missing"
        data_gaps.append(f"Macroeconomic indicators: {reason}")

    # 8. Extract Comparable Events
    comp_envelope = state.get("comparable_results")
    comparable_events = []
    if comp_envelope and comp_envelope["status"] == "success":
        comparable_events = comp_envelope["data"]
    else:
        reason = comp_envelope.get("reason", "unavailable") if comp_envelope else "missing"
        data_gaps.append(f"Comparable events matching: {reason}")

    # 9. Extract Previous Publications
    prev_envelope = state.get("publication_results")
    previous_publications = []
    if prev_envelope and prev_envelope["status"] == "success":
        previous_publications = prev_envelope["data"]
    else:
        reason = prev_envelope.get("reason", "unavailable") if prev_envelope else "missing"
        data_gaps.append(f"Previous coverage lookup: {reason}")

    packet = ResearchPacket(
        event=event_dict,
        current_facts=current_facts,
        historical_events=historical_events,
        historical_articles=historical_articles,
        official_disclosures=official_disclosures,
        comparable_events=comparable_events,
        market_context=market_context,
        macro_context=macro_context,
        previous_publications=previous_publications,
        sources=sources_list,
        data_gaps=data_gaps
    )

    return {"compiled_packet": packet}

# Compile Workflow
workflow = StateGraph(ResearchState)

workflow.add_node("historical", node_historical)
workflow.add_node("official", node_official)
workflow.add_node("market", node_market)
workflow.add_node("macro", node_macro)
workflow.add_node("comparable", node_comparable)
workflow.add_node("publication", node_publication)
workflow.add_node("aggregator", node_aggregator)

# Sequential execution chain to guarantee transaction safety across all databases
workflow.add_edge(START, "historical")
workflow.add_edge("historical", "official")
workflow.add_edge("official", "market")
workflow.add_edge("market", "macro")
workflow.add_edge("macro", "comparable")
workflow.add_edge("comparable", "publication")
workflow.add_edge("publication", "aggregator")
workflow.add_edge("aggregator", END)

research_graph = workflow.compile()
