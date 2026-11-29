
from app.config import settings

_model = None


def get_model():
    global _model

    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(
            settings.EMBEDDING_MODEL,
            device="cpu"
        )

    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    vectors = get_model().encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        batch_size=8
    )

    return vectors.tolist()


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
