# agents/researcher.py
import logging
from storage.vector_store import search_similar
from ingestion.stockdata_client import fetch_similar_news
from agents.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger("FinanceNewsAgent.Researcher")

RESEARCH_PROMPT = ChatPromptTemplate.from_template("""
You are a financial research analyst. Given a current news item and related
historical articles, produce a structured dossier.

Current news:
Title: {title}
Summary: {summary}

Related historical context:
{history}

Produce:
1. Key facts of the current event
2. Relevant background/history
3. Why this matters for Indian markets/investors/businesses
4. Key entities involved
5. Open questions / what to watch next

Be factual. Do not invent facts not present in the inputs.
""")

def research_node(state):
    logger.info("Researcher node starting...")
    article = state["current_article"]
    
    # 1. Search vector DB for historical articles
    query = f"{article['title']}. {article.get('summary','')}"
    history_hits = []
    try:
        history_hits = search_similar(query, top_k=5, exclude_id=article.get("id"))
    except Exception as e:
        logger.error(f"Failed to query vector store: {e}")
        
    # 2. Optionally query StockData similar articles API
    if article.get("uuid"):
        try:
            sd_hits = fetch_similar_news(article["uuid"], limit=3)
            # Standardise StockData hits structure to match DB schema
            for h in sd_hits:
                h["id"] = None
                h["source"] = "StockData"
                h["published_at"] = ""
            history_hits += sd_hits
        except Exception as e:
            logger.error(f"StockData similar-news lookup failed: {e}")

    # Format history text
    history_text = "\n\n".join(
        f"- {h['title']}: {h.get('summary','')}" 
        for h in history_hits
    ) if history_hits else "No prior related articles found in the archive."

    # 3. Call LLM to compile research dossier
    llm = get_llm(temperature=0.2)
    chain = RESEARCH_PROMPT | llm
    
    try:
        result = chain.invoke({
            "title": article["title"],
            "summary": article.get("summary", ""),
            "history": history_text
        })
        dossier = result.content
    except Exception as e:
        logger.error(f"LLM call failed in researcher: {e}")
        dossier = f"Dossier compiling current event: {article['title']}.\nDetails: {article.get('summary', '')}"

    state["dossier"] = dossier
    state["history_sources"] = history_hits

    # 4. Generate Fact Sheet with verified facts for Writer & Fact-Checker
    facts = [
        f"Published Date: {article.get('published_at')}", 
        f"Source: {article.get('source')}",
        f"Title: {article.get('title')}",
        f"Key details: {article.get('summary','')}"
    ]
    state["fact_sheet"] = "\n".join(facts)
    logger.info("Researcher node finished.")
    return state
