# Indian Finance News → AI Blog Agent

A resilient, multi-agent pipeline built with **LangGraph**, **Qdrant**, **SQLite**, and **Groq/Ollama** that ingests Indian business, finance, and government news, matches it against historical vector context, generates price trend charts from Yahoo Finance, drafts retail-friendly compliant blog posts, and serves them to an interactive glassmorphic web review dashboard.

---

## 1. Project Workflow

The following diagram illustrates the data ingestion, database indexing, multi-agent orchestration, and human-in-the-loop review pipeline.

```mermaid
graph TD
    %% Ingestion Layer
    subgraph Ingestion ["1. Ingestion Layer"]
        A1["Marketaux API"] -->|Raw Articles| B["Merge & Clean"]
        A2["Alpha Vantage API"] -->|Raw Articles| B
        A3["StockData API"] -->|Raw Articles| B
        A4["RSS Feeds (ET/MC/Mint/RBI)"] -->|Raw Articles| B
    end

    %% Preprocessing & Storage
    subgraph Processing ["2. Storage & Semantic Dedup"]
        B --> C["Sentence-Transformer (MiniLM-L6-v2)"]
        C -->|Deduplicate & Cluster| D[("SQLite DB (Exact Dedup + Raw Store)")]
        C -->|Deterministic UUID Conversion| E[("Qdrant Vector DB (Historical Archive)")]
    end

    %% LangGraph Agents
    subgraph Agents ["3. Multi-Agent LangGraph Pipeline"]
        D -->|Current Target Article| F1["Researcher Node"]
        E -->|Semantic Search Similar| F1
        F1 -->|1. Dossier & Fact Sheet| F2["Chart Agent Node"]
        
        F2 -->|yfinance query| F2_1{"Needs Chart?"}
        F2_1 -->|Yes| F2_2["Matplotlib Generator"]
        F2_2 -->|Save outputs/charts/*.png| F3["Writer Node"]
        F2_1 -->|No| F3
        
        F3 -->|2. Draft Blog with [CHART] + Unsplash Cover| F4["Fact Checker Node"]
        F4 -->|3. Ground Check against Fact Sheet| F5["Compliance Evaluator (JSON ok/issues)"]
    end

    %% Web UI Workspace
    subgraph WebUI ["4. Human-in-the-Loop Web Interface"]
        F5 --> G[("pending/queue.json & pending/*.md")]
        H["FastAPI Web Dashboard (port 8000)"] -->|Loads Queue| G
        
        H -->|Edit| H1["Inline Markdown Editor"]
        H1 -->|Update Draft| G
        
        H -->|Approve| H2["Approve & Publish Action"]
        H2 -->|Rewrite Chart Paths & Move| I[("outputs/*.md (Published Blog)")]
        
        H -->|Reject| H3["Reject Action"]
        H3 -->|Delete File| G
        
        H -->|Trigger Ingestion| H4["Run Ingestion API"]
        H4 -->|Triggers Ingest Thread| Ingestion
    end
    
    classDef storage fill:#1e293b,stroke:#38bdf8,stroke-width:2px,color:#f8fafc;
    classDef agent fill:#0f172a,stroke:#10b981,stroke-width:2px,color:#f8fafc;
    classDef decision fill:#312e81,stroke:#f59e0b,stroke-width:1px,color:#f8fafc;
    
    class D,E,G,I storage;
    class F1,F2,F3,F4,F5 agent;
    class F2_1 decision;
```

---

## 2. Ingestion & API Layer

The system aggregates news from **four parallel sources** and filters them according to a **16-category taxonomy** (e.g., Equity Markets, Earnings, RBI Policy, Banking, IPOs, taxation, etc.) using custom REST parameters:

1. **Marketaux**: Restricts country queries to India (`countries=in`) and filters search criteria using query strings and `entity_types` (such as `index`, `equity`).
2. **Alpha Vantage**: Provides global monetary, fiscal, and financial market sentiment data.
3. **StockData.org**: Ingests India-specific news filtered by industries and matches it against a native similar-articles endpoint.
4. **Curated RSS Feeds**: Directly queries precise section feeds from *Economic Times*, *Moneycontrol*, *LiveMint*, and *RBI Press Releases*. General feeds are run through an inline keyword classifier before storage.
5. **yfinance (Yahoo Finance)**: Fetches historical stock price trends for major Indian equities (e.g., RELIANCE.NS, TCS.NS) and indexes (^NSEI, ^BSESN) to construct visual trend assets.
6. **Unsplash API**: Queries high-quality, abstract landscape imagery based on the article's category. Features a local **24-hour file-based cache** to stay well within free API limits.

---

## 3. Multi-Agent Logic & Orchestration

The pipeline is compiled using **LangGraph** to coordinate sequential node transitions, using state objects to propagate information:

* **Researcher Agent**: Takes the target article and queries the local Qdrant collection for historical similar posts. It compiles a **Facts Dossier** (for background context) and an exact metric **Fact Sheet** (sources, dates, and numbers) that the downstream nodes are restricted to use verbatim.
* **Chart Agent**: Reads the article category. If it is chart-relevant (such as *Equity Markets* or *Earnings*), it determines which stock or index is central to the text, queries Yahoo Finance, and invokes the **Matplotlib Generator** to output a dark-themed chart PNG. For policy or opinion pieces (e.g. *Regulatory* or *Taxation*), it skips charting to control costs.
* **Writer Agent**: Translates the research dossier into an engaging 600-900 word Markdown blog post. It places the Unsplash cover photo, embeds the generated trend chart relatively, explains financial jargon, and appends a standard investment disclaimer.
* **Fact-Checker Agent**: Evaluates the drafted blog post against the original **Fact Sheet** ground-truth data. It checks all dates, percentages, and metrics to ensure zero hallucinations. If it detects unverified facts or incorrect metrics, it outputs a warning list flagged for the editor.

---

## 4. Setup & Running

### 1. Environment Configuration
Create a `.env` file in the root folder with the following parameters:
```env
MARKETAUX_API_TOKEN=your_marketaux_token
ALPHAVANTAGE_API_KEY=your_alphavantage_key
STOCKDATA_API_TOKEN=your_stockdata_token
QDRANT_URL=your_qdrant_cluster_url
QDRANT_API_KEY=your_qdrant_api_key
GROQ_API_KEY=your_groq_api_key
UNSPLASH_ACCESS_KEY=your_unsplash_access_key
```
*Note: If API keys are missing, the pipeline gracefully switches to offline Mode (using local RSS feeds, an in-memory/disk vector store at `./qdrant_db`, and a custom local `MockChatModel`).*

### 2. Dependencies
Install all requirements inside a virtual environment:
```bash
python -m venv venv
.\venv\Scripts\activate       # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```

### 3. Run Ingestion & Multi-Agent Compilation
To trigger the automated ingestion and agent generation run manually:
```bash
python main.py
```

### 4. Launch the Web Dashboard
Start the FastAPI server:
```bash
python app.py
```
Open your browser and navigate to **`http://127.0.0.1:8000/`** to access the review queue dashboard. You can review, edit markdown, check fact-check warnings, trigger manual ingestion, and approve/reject drafts directly from the interface.
