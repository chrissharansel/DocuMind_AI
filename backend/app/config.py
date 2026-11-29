
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "DocuMind AI"

    MONGODB_URI: str
    MONGODB_DATABASE: str = "documind"

    METADATA_COLLECTION: str = "document_metadata"
    BLOB_COLLECTION: str = "document_blobs"
    INDEX_COLLECTION: str = "document_index_status"

    CHROMA_PATH: str = "./storage/chroma"
    CHROMA_COLLECTION: str = "documind_chunks"

    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 75
    TOP_K: int = 5

    COPILOT_GITHUB_TOKEN: str = ""
    COPILOT_MODEL: str = "auto"

    # Frontend CORS origins (comma-separated)
    CORS_ORIGIN: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
