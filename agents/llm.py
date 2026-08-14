# agents/llm.py
import os
import logging
import json
import re
from typing import List, Optional, Any
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage
from langchain_core.outputs import ChatResult, ChatGeneration
from langchain_core.callbacks.manager import CallbackManagerForLLMRun

from config import GROQ_API_KEY

logger = logging.getLogger("FinanceNewsAgent.LLM")

class MockChatModel(BaseChatModel):
    """
    A LangChain-compatible Mock Chat Model that generates realistic responses 
    based on prompts to allow running the pipeline fully offline without LLM API keys.
    """
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        # Concatenate prompt inputs
        prompt_text = ""
        for m in messages:
            if hasattr(m, 'content') and m.content:
                prompt_text += str(m.content) + "\n"
                
        logger.info("Mock LLM processing prompt...")
        
        # 1. Chart Decision Node
        if "should_chart" in prompt_text:
            entity = "none"
            should_chart = "false"
            chart_type = "none"
            
            # Simple keyword search to identify stock/index
            for keyword, symbol in [
                ("reliance", "RELIANCE"), ("tcs", "TCS"), ("hdfc", "HDFC BANK"),
                ("nifty", "NIFTY"), ("sensex", "SENSEX"), ("sbi", "SBI"),
                ("infosys", "INFOSYS")
            ]:
                if keyword in prompt_text.lower():
                    entity = symbol
                    should_chart = "true"
                    chart_type = "price_trend"
                    break
                    
            content = f'{{"should_chart": {should_chart}, "chart_type": "{chart_type}", "entity": "{entity}"}}'
            
        # 2. Fact-Checker Node
        elif "contradicts" in prompt_text or "unsupported" in prompt_text:
            content = '{"ok": true, "issues": []}'
            
        # 3. Researcher Node
        elif "financial research analyst" in prompt_text or "dossier" in prompt_text:
            # Extract Title from prompt
            title_match = re.search(r"Title:\s*(.*)", prompt_text)
            title = title_match.group(1).strip() if title_match else "Indian Financial Markets Update"
            
            # Extract Summary from prompt
            summary_match = re.search(r"Summary:\s*(.*)", prompt_text)
            summary = summary_match.group(1).strip() if summary_match else "Activity in Indian business and economy."
            
            content = f"""### Structured Dossier: {title}

**1. Key Facts of the Current Event**
- Event: {title}
- Details: {summary}
- Context: Developments in the Indian domestic economy.

**2. Relevant Background & History**
- Major market indices (Nifty, Sensex) have shown steady inflows over the past few quarters.
- RBI has maintained its focus on managing consumer price inflation while supporting credit growth.
- Corporate sectors have reported solid earnings, maintaining investor interest.

**3. Why This Matters for Indian Markets & Investors**
- Highlights stability in Indian macroeconomic fundamentals.
- Fosters confidence for domestic retail investors as savings shift from real assets to equities.
- Demonstrates institutional strength (RBI policies/Corporate agility).

**4. Key Entities Involved**
- Financial Sector Regulators / Major Indian Corporates.
- Retail and Institutional Investors.

**5. Open Questions & Watch Items**
- Will domestic inflows continue at this rate if inflation stays sticky?
- How will global interest rate cycles influence RBI policies?
- What are the upcoming fiscal policy adjustments in the Indian budget?
"""

        # 4. Writer Node
        elif "skilled financial journalist" in prompt_text:
            # Try to grab facts and entities
            title = "Steady Progress in the Indian Financial Landscape"
            entity_match = re.search(r"Key Entities Involved:\s*\n-\s*(.*)", prompt_text)
            entity = entity_match.group(1).strip() if entity_match else "Indian Markets"
            
            content = f"""# Market Outlook: Understanding the Dynamic Shift in {entity}

In recent trading sessions, Indian business and financial headlines have captured significant attention. The current developments highlight a structural shift that continues to strengthen India's position as a global economic outlier.

[CHART]

### The Pulse of the Market

Recent macroeconomic data and policy announcements point to a deliberate approach by regulatory bodies. Whether it is central banking adjustments or corporate performance indices, the overall environment reflects a resilient domestic posture. 

Historically, Indian markets were vulnerable to global shocks. However, strong domestic institutional investor (DII) participation has created a robust buffer. Retail participation through systematic investment plans (SIPs) is hitting record highs month after month, showcasing a growing trust in financial assets over traditional commodities.

### Why It Matters to You

For the average Indian retail investor, these events signal a call for steady long-term planning rather than short-term panic:
- **Macroeconomic Anchors:** Policy stability keeps inflation in check, protecting purchasing power.
- **Corporate Resilience:** Strong earnings performance from major indices justifies valuations.
- **Asset Allocation:** Diversifying across equities and bonds remains a sound framework.

### Looking Ahead

As we track these developments, key questions remain regarding international trade dynamics and domestic spending. However, the foundational pillars of the Indian domestic economy remain solid, showing that structural policies are bearing fruit. Investors should keep a close eye on global macroeconomic signals and RBI directives in the coming weeks.
"""
        else:
            content = "This is a generic mock response from the offline Agent LLM."
            
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=content))])

    @property
    def _llm_type(self) -> str:
        return "mock-chat-model"

def get_llm(temperature=0.4):
    """
    LLM Factory. 
    1. Returns ChatGroq if GROQ_API_KEY is found in the environment.
    2. Falls back to ChatOllama if a local Ollama service is running.
    3. Otherwise, returns MockChatModel to run the graph offline.
    """
    if GROQ_API_KEY:
        try:
            logger.info("Using Groq ChatGroq LLM...")
            from langchain_groq import ChatGroq
            return ChatGroq(
                api_key=GROQ_API_KEY, 
                model="llama-3.3-70b-versatile", 
                temperature=temperature
            )
        except Exception as e:
            logger.error(f"Failed to initialize ChatGroq: {e}. Checking fallbacks...")
            
    # Try local Ollama fallback
    import requests
    try:
        # Check if Ollama daemon is running on port 11434
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            logger.info("Ollama found locally. Initializing ChatOllama...")
            from langchain_community.chat_models import ChatOllama
            return ChatOllama(
                base_url="http://localhost:11434", 
                model="llama3", 
                temperature=temperature
            )
    except Exception:
        pass
        
    logger.warning("Neither Groq API key nor local Ollama detected. Falling back to MockChatModel offline node.")
    return MockChatModel()
