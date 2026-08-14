# agents/graph.py
import logging
from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional, List, Dict, Any
from agents.researcher import research_node
from agents.chart_agent import chart_node
from agents.writer import writer_node
from agents.fact_checker import fact_check_node

logger = logging.getLogger("FinanceNewsAgent.Graph")

class PipelineState(TypedDict):
    current_article: Dict[str, Any]
    dossier: Optional[str]
    fact_sheet: Optional[str]
    history_sources: Optional[List[Dict[str, Any]]]
    chart: Optional[Dict[str, Any]]
    blog_markdown: Optional[str]
    image: Optional[Dict[str, Any]]
    fact_check: Optional[Dict[str, Any]]

def build_graph():
    """
    Creates and compiles the LangGraph state graph.
    Flow: entry -> researcher -> chart_agent -> writer -> fact_checker -> END
    """
    logger.info("Building LangGraph state pipeline...")
    
    # Initialize the graph with our state definition
    workflow = StateGraph(PipelineState)
    
    # Add nodes to graph
    workflow.add_node("researcher", research_node)
    workflow.add_node("chart_agent", chart_node)
    workflow.add_node("writer", writer_node)
    workflow.add_node("fact_checker", fact_check_node)
    
    # Establish sequential flow
    workflow.set_entry_point("researcher")
    workflow.add_edge("researcher", "chart_agent")
    workflow.add_edge("chart_agent", "writer")
    workflow.add_edge("writer", "fact_checker")
    workflow.add_edge("fact_checker", END)
    
    # Compile graph
    compiled_graph = workflow.compile()
    logger.info("LangGraph pipeline compiled successfully.")
    return compiled_graph
