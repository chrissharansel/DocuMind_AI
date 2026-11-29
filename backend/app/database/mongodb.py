from pymongo import MongoClient, ASCENDING

from app.config import settings


client = MongoClient(
    settings.MONGODB_URI,
    serverSelectionTimeoutMS=5000,
    connectTimeoutMS=5000,
    maxPoolSize=5,
    minPoolSize=0,
    maxConnecting=2,
    retryWrites=True,
)
db = client[settings.MONGODB_DATABASE]

metadata_collection = db[settings.METADATA_COLLECTION]
blob_collection = db[settings.BLOB_COLLECTION]
index_collection = db[settings.INDEX_COLLECTION]
chunks_collection = db[settings.CHUNKS_COLLECTION]
chat_history_collection = db["chat_history"]


def ensure_indexes():
    """Create ordinary MongoDB indexes used by the application.

    The Atlas Vector Search index is created separately in the Atlas UI.
    """
    metadata_collection.create_index(
        [("document_id", ASCENDING)],
        unique=True
    )
    metadata_collection.create_index([("category", ASCENDING)])
    metadata_collection.create_index([("tags", ASCENDING)])

    blob_collection.create_index(
        [("document_id", ASCENDING)],
        unique=True
    )

    index_collection.create_index(
        [("document_id", ASCENDING)],
        unique=True
    )

    chunks_collection.create_index(
        [("document_id", ASCENDING), ("chunk_index", ASCENDING)],
        name="document_chunk_lookup"
    )
    chunks_collection.create_index(
        [("category", ASCENDING)],
        name="chunk_category_lookup"
    )


def ping_mongodb():
    client.admin.command("ping")
    return {
        "connected": True,
        "database": settings.MONGODB_DATABASE
    }
