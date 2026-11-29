import json
import hashlib
import mimetypes
from pathlib import Path
from datetime import datetime, timezone
from bson.binary import Binary
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING
import os

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DOC_DIR = DATA_DIR / "documents"
MANIFEST = DATA_DIR / "manifest.json"

def main():
    load_dotenv(ROOT / ".env")
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise RuntimeError("Set MONGODB_URI in backend/.env")

    db_name = os.getenv("MONGODB_DATABASE", "documind")
    metadata_name = os.getenv("METADATA_COLLECTION", "document_metadata")
    blobs_name = os.getenv("BLOB_COLLECTION", "document_blobs")

    client = MongoClient(uri, serverSelectionTimeoutMS=10000)
    db = client[db_name]
    metadata = db[metadata_name]
    blobs = db[blobs_name]

    metadata.create_index([("document_id", ASCENDING)], unique=True)
    metadata.create_index([("category", ASCENDING)])
    blobs.create_index([("document_id", ASCENDING)], unique=True)

    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    inserted = updated = 0
    now = datetime.now(timezone.utc)

    for item in entries:
        path = DOC_DIR / item["filename"]
        if not path.exists():
            print(f"SKIP missing file: {path}")
            continue

        file_bytes = path.read_bytes()
        checksum = hashlib.sha256(file_bytes).hexdigest()
        content_type = item.get("content_type") or mimetypes.guess_type(path.name)[0] or "application/octet-stream"

        metadata_doc = {
            **item,
            "file_size": len(file_bytes),
            "checksum": checksum,
            "updated_at": now,
        }
        metadata_result = metadata.update_one(
            {"document_id": item["document_id"]},
            {"$set": metadata_doc, "$setOnInsert": {"created_at": now}},
            upsert=True
        )

        blob_doc = {
            "document_id": item["document_id"],
            "filename": path.name,
            "content_type": content_type,
            "file_data": Binary(file_bytes),
            "file_size": len(file_bytes),
            "checksum": checksum,
            "updated_at": now,
        }
        blobs.update_one(
            {"document_id": item["document_id"]},
            {"$set": blob_doc, "$setOnInsert": {"created_at": now}},
            upsert=True
        )

        if metadata_result.upserted_id:
            inserted += 1
        else:
            updated += 1
        print(f"Loaded: {item['title']} [{item['file_format']}]")

    print("\nDocuMind dataset load complete")
    print(f"Database: {db_name}")
    print(f"Metadata collection: {metadata_name}")
    print(f"Blob collection: {blobs_name}")
    print(f"Documents in manifest: {len(entries)}")
    print(f"Inserted metadata records: {inserted}")
    print(f"Updated metadata records: {updated}")
    print("Blob files are stored separately as BSON Binary.")
    client.close()

if __name__ == "__main__":
    main()
