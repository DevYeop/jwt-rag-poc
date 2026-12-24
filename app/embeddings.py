from functools import lru_cache

MODEL_NAME = "intfloat/multilingual-e5-small"


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME)


def embed(text, kind):
    """kind는 'query' 또는 'passage' (e5 모델의 접두어 규칙)."""
    return _model().encode(f"{kind}: {text}", normalize_embeddings=True).tolist()
