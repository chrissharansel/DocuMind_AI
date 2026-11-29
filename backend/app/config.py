from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "DocuMind AI"

    MONGODB_URI: str
    MONGODB_DATABASE: str = "documind"

    METADATA_COLLECTION: str = "document_metadata"
    BLOB_COLLECTION: str = "document_blobs"
    INDEX_COLLECTION: str = "document_index_status"
    CHUNKS_COLLECTION: str = "document_chunks"

    # Must match the Atlas Vector Search index created in MongoDB Atlas.
    VECTOR_SEARCH_INDEX: str = "documind_chunks_auto"
    VOYAGE_MODEL: str = "voyage-4"

    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 75
    TOP_K: int = 5

    COPILOT_MODEL: str = "auto"
    COPILOT_RUNTIME_URL: str = ""  # Public Render HTTPS URL for the Copilot bridge
    COPILOT_RUNTIME_API_TOKEN: str = ""  # Shared bearer token; same value on both services

    # Comma-separated frontend origins.
    CORS_ORIGIN: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
