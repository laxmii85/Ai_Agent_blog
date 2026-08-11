from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str
    PROJECT_NAME: str = "FinTrade AI"
    ENVIRONMENT: str = "development"

    # Gemini Config
    GEMINI_API_KEY: str = ""
    GEMINI_EMBEDDING_MODEL: str = "text-embedding-004"
    GEMINI_EMBEDDING_DIMENSION: int = 768

    # Qdrant Config
    QDRANT_PATH: str = "./qdrant_data"
    QDRANT_COLLECTION: str = "article_embeddings"

    # Deduplication / Clustering Config
    SEMANTIC_DUPLICATE_THRESHOLD: float = 0.92
    EVENT_SIMILARITY_THRESHOLD: float = 0.75
    EVENT_TEMPORAL_WINDOW_DAYS: int = 3

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
