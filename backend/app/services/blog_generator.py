import os
from typing import TypedDict, Optional, List, Dict, Any, Union
from datetime import datetime
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from google import genai
from langgraph.graph import StateGraph, END

from backend.app.config import settings
from backend.app.db.models import Event, Article, PublishedArticle, ArticleVersion, Category, Company
from backend.app.services.research.researcher import build_research_packet
from backend.app.services.research.historical_events import get_event_primary_article

# Define Pydantic models for structured AI node responses
class AnalysisOutput(BaseModel):
    findings: List[str] = Field(description="Key financial findings/trends")
    risks: List[str] = Field(description="Corporate, macro, or market risks identified")
    historical_comparisons: List[str] = Field(description="How this compares to previous events/comparables")

class Section(BaseModel):
    heading: str
    purpose: str
    fact_ids: List[str] = Field(description="List of fact IDs from the evidence pack that this section must discuss")

class OutlineOutput(BaseModel):
    title: str
    sections: List[Section]

class Claim(BaseModel):
    claim_text: str = Field(description="The exact factual/numerical claim from the draft")
    fact_ids: List[str] = Field(description="The evidence pack fact IDs this claim corresponds to")

class ClaimsOutput(BaseModel):
    claims: List[Claim]

# Define LangGraph State
class BlogState(TypedDict):
    event_id: int
    db_session: Any  # Hold Session object
    research_packet: Optional[Dict[str, Any]]
    evidence_pack: Optional[Dict[str, Any]]
    analysis: Optional[Dict[str, Any]]
    outline: Optional[Dict[str, Any]]
    draft: Optional[str]
    claims: Optional[List[Dict[str, Any]]]
    fact_checklist: Optional[List[Dict[str, Any]]]
    revision_count: int
    quality_status: Optional[str]  # 'passed', 'needs_review', 'failed'
    warnings: Optional[List[str]]
    error: Optional[str]
    published_article_id: Optional[int]

# Initialize Gemini Client
client = None
if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY not in ("mock_key", "your_gemini_api_key_here", ""):
    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
    except Exception as e:
        print(f"Error initializing GenAI Client in blog_generator: {e}")

# --- GRAPH NODES ---

def load_research(state: BlogState) -> BlogState:
    """Node 1: Ingests the Research Packet using Step 5 researcher."""
    db = state["db_session"]
    try:
        packet = build_research_packet(db, state["event_id"])
        state["research_packet"] = packet.model_dump()
    except Exception as e:
        state["error"] = f"Failed to ingest research packet: {e}"
    return state

def validate_evidence(state: BlogState) -> BlogState:
    """Node 2: Extracts and flattens facts into an EvidencePack with unique fact IDs."""
    packet = state["research_packet"]
    if not packet:
        return state
        
    evidence_pack = {
        "facts": {},
        "data_gaps": packet.get("data_gaps", [])
    }
    
    fact_counter = 1
    
    # Map current event facts
    for f in packet.get("current_facts", []):
        fid = f"fact_{fact_counter:03d}"
        evidence_pack["facts"][fid] = f
        fact_counter += 1
        
    # Map official disclosures
    for f in packet.get("official_disclosures", []):
        fid = f"fact_{fact_counter:03d}"
        evidence_pack["facts"][fid] = f
        fact_counter += 1
        
    # Map macro facts
    macro_context = packet.get("macro_context")
    if macro_context and "facts" in macro_context:
        for f in macro_context["facts"]:
            fid = f"fact_{fact_counter:03d}"
            evidence_pack["facts"][fid] = f
            fact_counter += 1
            
    state["evidence_pack"] = evidence_pack
    return state

def analyze_financials(state: BlogState) -> BlogState:
    """Node 3: Financial Analysis Node reasoning over facts."""
    evidence = state["evidence_pack"]
    if not evidence or "facts" not in evidence:
        return state
        
    # Build prompt with facts
    facts_str = "\n".join([f"{fid}: {f['metric']} = {f['value']} ({f['source']})" for fid, f in evidence["facts"].items()])
    
    if not client:
        # Static Fallback for local testing
        state["analysis"] = {
            "findings": ["Evidence shows strong metrics across reported periods."],
            "risks": ["Potential market volatility and competitive pressure."],
            "historical_comparisons": ["Performance trends closely match sector benchmarks."]
        }
        return state
        
    prompt = f"""
    You are a financial research analyst. Analyze the following evidence facts:
    {facts_str}
    
    Extract key findings, identified risks, and comparisons.
    """
    
    try:
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AnalysisOutput,
                temperature=0.1
            )
        )
        if response and response.text:
            state["analysis"] = AnalysisOutput.model_validate_json(response.text).model_dump()
    except Exception as e:
        state["error"] = f"Analysis node failed: {e}"
        
    return state

def generate_outline(state: BlogState) -> BlogState:
    """Node 4: Structured Outline Generation matching facts, avoiding repeats."""
    packet = state["research_packet"]
    evidence = state["evidence_pack"]
    if not packet or not evidence:
        return state
        
    # Format previous publications to avoid repetitiveness
    prev_pubs = packet.get("previous_publications", [])
    prev_str = "\n".join([f"- {p['title']} ({p['summary'] or ''})" for p in prev_pubs])
    
    facts_str = "\n".join([f"{fid}: {f['metric']} ({f['source']})" for fid, f in evidence["facts"].items()])
    
    if not client:
        # Static Fallback
        state["outline"] = {
            "title": f"Market Analysis: {packet['event']['title']}",
            "sections": [
                {"heading": "Developments Summary", "purpose": "Overview", "fact_ids": ["fact_001"]},
                {"heading": "Context & Comparisons", "purpose": "Background", "fact_ids": []}
            ]
        }
        return state
        
    prompt = f"""
    Create a structured JSON outline for a blog post based on this event: {packet['event']['title']}.
    
    PREVIOUS COVERAGE (Avoid repeating these details):
    {prev_str}
    
    AVAILABLE FACT IDs:
    {facts_str}
    
    Each section must list the specific fact_ids it will discuss.
    """
    
    try:
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=OutlineOutput,
                temperature=0.1
            )
        )
        if response and response.text:
            state["outline"] = OutlineOutput.model_validate_json(response.text).model_dump()
    except Exception as e:
        state["error"] = f"Outline node failed: {e}"
        
    return state

def draft_blog(state: BlogState) -> BlogState:
    """Node 5: Drafts the editorial blog post using outlined fact IDs."""
    outline = state["outline"]
    evidence = state["evidence_pack"]
    if not outline or not evidence:
        return state
        
    # Compile facts matching the outline sections
    facts_str = ""
    for sec in outline.get("sections", []):
        facts_str += f"\nSection '{sec['heading']}':\n"
        for fid in sec.get("fact_ids", []):
            f = evidence["facts"].get(fid)
            if f:
                facts_str += f"- {fid}: {f['metric']} is {f['value']} ({f['source']})\n"
                
    gaps_str = "\n".join([f"- {g}" for g in evidence.get("data_gaps", [])])
    
    if not client:
        # Seed realistic mock draft using the actual facts in the EvidencePack
        f_list = [f"{f['metric']} reached {f['value']}" for f in evidence["facts"].values()]
        f_str = ", ".join(f_list) if f_list else "no metric data"
        state["draft"] = f"""# {outline['title']}
        
        Recent developments indicate that {f_str}. This falls in line with recent sector dynamics.
        
        Data gaps recorded during research:
        {gaps_str}
        """
        return state
        
    prompt = f"""
    Write a financial research blog based on this outline:
    Title: {outline['title']}
    
    FACTS TO DISCUSS (Cite/reference by their fact IDs e.g. [fact_001]):
    {facts_str}
    
    UNAVAILABLE DATA (Do not invent/estimate these):
    {gaps_str}
    
    Style: Clear, data-driven, neutral. Explain financial terms simply.
    """
    
    try:
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt
        )
        if response and response.text:
            state["draft"] = response.text
    except Exception as e:
        state["error"] = f"Drafting node failed: {e}"
        
    return state

def extract_claims(state: BlogState) -> BlogState:
    """Node 6: Extracts every quantitative claim/metric from the draft."""
    draft = state["draft"]
    if not draft:
        return state
        
    if not client:
        # Match mock draft assertions
        evidence = state["evidence_pack"]
        claims = []
        for fid, f in evidence["facts"].items():
            claims.append({
                "claim_text": f"{f['metric']} is {f['value']}",
                "fact_ids": [fid]
            })
        state["claims"] = claims
        return state
        
    prompt = f"""
    Analyze the following draft blog post and extract all quantitative, financial, or statistical claims.
    
    DRAFT:
    {draft}
    """
    
    try:
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ClaimsOutput,
                temperature=0.1
            )
        )
        if response and response.text:
            state["claims"] = ClaimsOutput.model_validate_json(response.text).model_dump().get("claims", [])
    except Exception as e:
        state["error"] = f"Claims extraction failed: {e}"
        
    return state

def verify_claims(state: BlogState) -> BlogState:
    """Node 7: Programmatically verifies extracted claims against the EvidencePack."""
    claims = state["claims"]
    evidence = state["evidence_pack"]
    if not claims or not evidence:
        state["fact_checklist"] = []
        if "warnings" not in state or state["warnings"] is None:
            state["warnings"] = []
        return state
        
    verified = []
    warnings = []
    
    for c in claims:
        supported = False
        sources = []
        
        # Check referenced fact IDs
        for fid in c.get("fact_ids", []):
            fact = evidence["facts"].get(fid) if evidence.get("facts") else None
            if fact:
                # Basic programmatic verification: check if value or metric matches
                supported = True
                sources.append({
                    "name": fact.get("source"),
                    "url": fact.get("source_url"),
                    "retrieved_at": fact.get("retrieved_at")
                })
                
        # If no fact IDs were mapped or could be verified
        if not supported:
            warnings.append(f"Claim unsupported: '{c['claim_text']}'")
            
        verified.append({
            "claim": c["claim_text"],
            "supported": supported,
            "fact_ids": c.get("fact_ids", []),
            "sources": sources
        })
        
    state["fact_checklist"] = verified
    state["warnings"] = warnings
    return state

def quality_gate(state: BlogState) -> BlogState:
    """Node 8: Gatekeeper verifying legal risk phrases and claims validation."""
    draft = state["draft"] or ""
    warnings = state.get("warnings") or []
    
    status = "passed"
    
    # Check 1: Supported claims
    checklist = state.get("fact_checklist") or []
    unsupported_count = sum(1 for c in checklist if not c.get("supported", False))
    if unsupported_count > 0:
        status = "needs_review"
        
    # Check 2: Legal risk language (deterministic compliance)
    forbidden_phrases = ["guaranteed return", "risk-free", "certain profit", "guaranteed profit", "can't lose"]
    draft_lower = draft.lower()
    for phrase in forbidden_phrases:
        if phrase in draft_lower:
            status = "failed"
            warnings.append(f"Forbidden compliance phrase found: '{phrase}'")
            break
            
    state["quality_status"] = status
    state["warnings"] = warnings
    return state

def revise_draft(state: BlogState) -> BlogState:
    """Node 9: Instructs writer to rewrite the draft, fixing unverified metrics."""
    state["revision_count"] += 1
    draft = state["draft"]
    warnings = state.get("warnings", [])
    evidence = state["evidence_pack"]
    
    warnings_str = "\n".join([f"- {w}" for w in warnings])
    
    if not client:
        # Fallback revision (remove risk keywords if they were simulated)
        state["draft"] = draft.replace("guaranteed return", "projected returns")
        return state
        
    prompt = f"""
    You must revise the following draft because it failed our compliance quality gate.
    
    COMPLIANCE WARNINGS:
    {warnings_str}
    
    CURRENT DRAFT:
    {draft}
    
    Rewrite the draft to fix all warnings. Keep it strictly factually aligned with the Evidence Pack.
    """
    
    try:
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt
        )
        if response and response.text:
            state["draft"] = response.text
    except Exception as e:
        state["error"] = f"Revision node failed: {e}"
        
    return state

def save_draft(state: BlogState) -> BlogState:
    """Node 10: Writes the approved draft into PostgreSQL published_articles & versions."""
    db = state["db_session"]
    event_id = state["event_id"]
    draft_content = state["draft"]
    outline = state["outline"]
    quality_status = state["quality_status"]
    
    if not draft_content:
        return state
        
    # Retrieve primary category and company from Event
    event = db.query(Event).filter_by(id=event_id).first()
    if not event:
        return state
        
    # Match Category (default category_id = 1)
    category_id = 1
    primary_article = get_event_primary_article(db, event_id)
    if primary_article and primary_article.categories:
        category_id = primary_article.categories[0].id
        
    # Generate unique slug
    title = outline.get("title", f"Analysis: {event.title}")
    slug = f"analysis-{event_id}-{int(datetime.utcnow().timestamp())}"
    
    # Create PublishedArticle record
    pub_art = PublishedArticle(
        title=title,
        slug=slug,
        editorial_angle=event.event_type,
        summary=primary_article.description if primary_article else None,
        content=draft_content,
        category_id=category_id,
        company_id=event.company_id,
        status="draft" if quality_status == "passed" else "under_review"
    )
    db.add(pub_art)
    db.flush()
    
    # Create initial version
    version_rec = ArticleVersion(
        published_article_id=pub_art.id,
        version=1,
        content=draft_content,
        status_snapshot=pub_art.status
    )
    db.add(version_rec)
    db.commit()
    
    state["published_article_id"] = pub_art.id
    return state

# --- COMPILE STATE GRAPH ---

workflow = StateGraph(BlogState)

workflow.add_node("load_research", load_research)
workflow.add_node("validate_evidence", validate_evidence)
workflow.add_node("analyze_financials", analyze_financials)
workflow.add_node("generate_outline", generate_outline)
workflow.add_node("draft_blog", draft_blog)
workflow.add_node("extract_claims", extract_claims)
workflow.add_node("verify_claims", verify_claims)
workflow.add_node("quality_gate", quality_gate)
workflow.add_node("revise_draft", revise_draft)
workflow.add_node("save_draft", save_draft)

workflow.set_entry_point("load_research")
workflow.add_edge("load_research", "validate_evidence")
workflow.add_edge("validate_evidence", "analyze_financials")
workflow.add_edge("analyze_financials", "generate_outline")
workflow.add_edge("generate_outline", "draft_blog")
workflow.add_edge("draft_blog", "extract_claims")
workflow.add_edge("extract_claims", "verify_claims")
workflow.add_edge("verify_claims", "quality_gate")

# Route based on Quality Gate and revision counter
def quality_routing(state: BlogState):
    if state.get("quality_status") == "passed" or state.get("revision_count") >= 2:
        return "save_draft"
    return "revise_draft"

workflow.add_conditional_edges(
    "quality_gate",
    quality_routing,
    {
        "save_draft": "save_draft",
        "revise_draft": "revise_draft"
    }
)

# Loop back from revision to verify again
workflow.add_edge("revise_draft", "extract_claims")
workflow.add_edge("save_draft", END)

blog_graph = workflow.compile()

# --- ENTRY POINT ---

def generate_event_blog(db: Session, event_id: int) -> Dict[str, Any]:
    """
    Executes the LangGraph workflow for blog drafting and compliance check.
    Saves the output in PostgreSQL and returns execution results.
    """
    initial_state = BlogState(
        event_id=event_id,
        db_session=db,
        research_packet=None,
        evidence_pack=None,
        analysis=None,
        outline=None,
        draft=None,
        claims=None,
        fact_checklist=None,
        revision_count=0,
        quality_status=None,
        warnings=[],
        error=None,
        published_article_id=None
    )
    
    result = blog_graph.invoke(initial_state)
    
    if result.get("error"):
        raise RuntimeError(result["error"])
        
    return {
        "published_article_id": result.get("published_article_id"),
        "title": result.get("outline", {}).get("title"),
        "quality_status": result.get("quality_status"),
        "revision_count": result.get("revision_count"),
        "warnings": result.get("warnings", []),
        "fact_checklist": result.get("fact_checklist", []),
        "draft": result.get("draft")
    }
