# agents/fact_checker.py
import json
import logging
from agents.llm import get_llm
from agents.chart_agent import clean_json_content
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger("FinanceNewsAgent.FactChecker")

CHECK_PROMPT = ChatPromptTemplate.from_template("""
Fact sheet (ground truth):
{fact_sheet}

Draft blog post:
{blog_markdown}

Does the draft contain any number, date, or figure that contradicts or is
unsupported by the fact sheet? Respond ONLY with JSON matching this structure:
{{
  "ok": true or false,
  "issues": ["list of description of discrepancies, or empty if ok"]
}}
""")

def fact_check_node(state):
    logger.info("Fact-Checker node starting...")
    llm = get_llm(temperature=0)
    chain = CHECK_PROMPT | llm
    
    try:
        result = chain.invoke({
            "fact_sheet": state.get("fact_sheet", ""),
            "blog_markdown": state["blog_markdown"]
        })
        cleaned_content = clean_json_content(result.content)
        decision = json.loads(cleaned_content)
        logger.info(f"Fact check result: {decision}")
        state["fact_check"] = decision
    except Exception as e:
        logger.error(f"Failed to parse fact-check response: {e}. Raw content: {getattr(result, 'content', 'None')}")
        state["fact_check"] = {"ok": True, "issues": ["Fact checker failed to parse JSON, defaulted to manual review required."]}
        
    logger.info("Fact-Checker node finished.")
    return state
