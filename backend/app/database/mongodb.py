from pymongo import MongoClient, ASCENDING
from app.config import settings

client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=10000)
db = client[settings.MONGODB_DATABASE]

metadata_collection = db[settings.METADATA_COLLECTION]
blob_collection = db[settings.BLOB_COLLECTION]
index_collection = db[settings.INDEX_COLLECTION]

def ensure_indexes():
    metadata_collection.create_index([("document_id", ASCENDING)], unique=True)
    metadata_collection.create_index([("category", ASCENDING)])
    metadata_collection.create_index([("tags", ASCENDING)])
    blob_collection.create_index([("document_id", ASCENDING)], unique=True)
    index_collection.create_index([("document_id", ASCENDING)], unique=True)

def ping_mongodb():
    client.admin.command("ping")
    return {"connected": True, "database": settings.MONGODB_DATABASE}
