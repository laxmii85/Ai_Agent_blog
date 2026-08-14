# agents/chart_agent.py
import json
import re
import logging
from agents.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
from charts.chart_generator import generate_price_trend_chart

logger = logging.getLogger("FinanceNewsAgent.ChartAgent")

CHART_DECISION_PROMPT = ChatPromptTemplate.from_template("""
Given this research dossier and the article's category, decide if a chart would meaningfully help a reader.

Article Category: {category}

Dossier:
{dossier}

Respond ONLY with JSON matching this structure (no additional text, comments, or markdown blocks):
{{
  "should_chart": true or false,
  "chart_type": "price_trend" or "none",
  "entity": "a company symbol/name (e.g., RELIANCE, TCS, NIFTY, HDFCBANK) or null"
}}

Rules based on category:
- For "equity_markets", "earnings", "banking", or "ipo": try to chart the price trend (should_chart = true) if a specific tradeable company or index is central to the story.
- For "regulatory", "taxation_policy", "gov_finance", "macro_economy", "mutual_funds", or "global_markets": unless a specific stock price is central to the story, do NOT generate a chart (set should_chart to false).
""")

def clean_json_content(content):
    """
    Cleans markdown formatting and additional text surrounding a JSON response.
    """
    content = content.strip()
    # Strip markdown blocks
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\n", "", content)
        content = re.sub(r"\n```$", "", content)
    content = content.strip()
    
    # Locate first curly brace and last curly brace
    start_idx = content.find("{")
    end_idx = content.rfind("}")
    if start_idx != -1 and end_idx != -1:
        content = content[start_idx:end_idx + 1]
    return content

def chart_node(state):
    logger.info("Chart Agent node starting...")
    category = state["current_article"].get("category", "equity_markets")
    logger.info(f"Article category is '{category}'")
    
    llm = get_llm(temperature=0)
    chain = CHART_DECISION_PROMPT | llm
    
    try:
        result = chain.invoke({
            "dossier": state["dossier"],
            "category": category
        })
        cleaned_content = clean_json_content(result.content)
        decision = json.loads(cleaned_content)
        logger.info(f"Chart decision parsed: {decision}")
    except Exception as e:
        logger.error(f"Failed to parse chart decision: {e}. Raw content: {getattr(result, 'content', 'None')}")
        decision = {"should_chart": False}

    chart = None
    if decision.get("should_chart") and decision.get("entity") and decision.get("entity") != "null":
        entity = decision["entity"]
        chart_type = decision.get("chart_type")
        
        if chart_type == "price_trend":
            try:
                chart = generate_price_trend_chart(entity)
            except Exception as e:
                logger.error(f"Failed generating trend chart for '{entity}': {e}")

    state["chart"] = chart
    logger.info("Chart Agent node finished.")
    return state
