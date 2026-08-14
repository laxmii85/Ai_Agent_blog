# config.py
import os
from dotenv import load_dotenv

# Load from .env file
load_dotenv()

MARKETAUX_TOKEN = os.getenv("MARKETAUX_API_TOKEN")
ALPHAVANTAGE_KEY = os.getenv("ALPHAVANTAGE_API_KEY")
STOCKDATA_TOKEN = os.getenv("STOCKDATA_API_TOKEN")
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
UNSPLASH_ACCESS_KEY = os.getenv("UNSPLASH_ACCESS_KEY")

QDRANT_COLLECTION = "india_finance_news"
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Local db paths
DB_PATH = "news.db"
LOCAL_QDRANT_PATH = "./qdrant_db"
PENDING_DIR = "pending"
OUTPUTS_DIR = "outputs"
CHARTS_DIR = "outputs/charts"
