from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import List


class Settings(BaseSettings):
    PROJECT_NAME: str = "RAG AI Assistant"
    API_V1_STR: str = "/api"
    ALLOWED_ORIGINS: List[str] = ["*"]
    RETRIEVAL_TOP_K: int = 4
    SIMILARITY_THRESHOLD: float = 1.55
    MAX_CONTEXT_TOKENS: int = 420
    LLM_PROVIDER: str = "ollama"
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_MODEL: str = "qwen2.5:3b"
    OLLAMA_SAFE_INPUT_TOKENS: int = 3000
    OLLAMA_FALLBACK_TO_FLAN_T5: bool = False
    SUMMARIZE_BATCH_TOKENS: int = 550
    OLLAMA_SUMMARIZE_TIMEOUT: int = 240
    SUMMARIZE_MAP_MAX_TOKENS: int = 450
    SUMMARIZE_GROUP_MAX_TOKENS: int = 600
    SUMMARIZE_FINAL_MAX_TOKENS: int = 1000
    DATABASE_URL: str = "sqlite:///./app/data/chat_history.db"
    UPLOAD_DIR: str = "app/data/documents"
    VECTOR_DB_PATH: str = "app/data/vector_store"
    MAX_HISTORY_TURNS: int = 3
    MAX_HISTORY_TOKENS: int = 600

    model_config = ConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
