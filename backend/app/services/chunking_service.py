from app.config import settings

def split_into_chunks(text: str) -> list[str]:
    words = text.split()
    size = settings.CHUNK_SIZE
    overlap = settings.CHUNK_OVERLAP

    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Invalid CHUNK_SIZE / CHUNK_OVERLAP configuration")

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + size, len(words))
        chunk = " ".join(words[start:end]).strip()
        if chunk:
            chunks.append(chunk)
        if end == len(words):
            break
        start = end - overlap
    return chunks
