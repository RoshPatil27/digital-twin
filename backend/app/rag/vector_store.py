"""
Personal Knowledge Base (vector store).

Every work session and communication log the user creates is embedded
and stored here, namespaced per-user (`collection name = f"user_{id}"`).
This is what the Generative AI Personal Assistant retrieves from — it
only ever answers from the user's own logged history, never invented
context, which keeps it honest and avoids hallucinated "facts" about the
user's work.
"""
import hashlib
import re

import numpy as np
import chromadb
from chromadb import Documents, EmbeddingFunction, Embeddings
from app.config import settings

_client = chromadb.PersistentClient(path=settings.CHROMA_DIR)


class HashingEmbeddingFunction(EmbeddingFunction):
    """
    Deterministic, dependency-free embedding function.

    Chroma's default and sentence-transformer embedding functions both
    pull model weights from the Hugging Face hub at first use — fine
    when that network access is available, but not something this app
    should hard-require just to log a note. This uses the classic
    hashing-trick (word n-grams hashed into a fixed-size vector, TF
    weighted, L2 normalized): no downloads, fully deterministic, good
    enough for retrieving "which of MY OWN past entries relate to this
    question" over a personal, single-user corpus.

    Swap in `chromadb.utils.embedding_functions.SentenceTransformerEmbeddingFunction`
    for higher-quality semantic retrieval in an environment with HF hub access —
    only this class needs to change.
    """

    def __init__(self, dim: int = 384):
        self.dim = dim

    def _embed_one(self, text: str) -> list[float]:
        vec = np.zeros(self.dim, dtype=np.float32)
        tokens = re.findall(r"[a-zA-Z0-9]+", text.lower())
        grams = tokens + [f"{a}_{b}" for a, b in zip(tokens, tokens[1:])]
        for g in grams:
            h = int(hashlib.md5(g.encode()).hexdigest(), 16)
            idx = h % self.dim
            sign = 1.0 if (h // self.dim) % 2 == 0 else -1.0
            vec[idx] += sign
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed_one(t) for t in input]


_embedding_fn = HashingEmbeddingFunction()


def _collection_name(user_id: int) -> str:
    return f"user_{user_id}_history"


def get_collection(user_id: int):
    return _client.get_or_create_collection(
        name=_collection_name(user_id),
        embedding_function=_embedding_fn,
    )


def upsert_document(user_id: int, doc_id: str, text: str, metadata: dict):
    print("UPSERT CALLED")
    print(user_id)
    print(doc_id)

    collection = get_collection(user_id)

    collection.upsert(
        ids=[doc_id],
        documents=[text],
        metadatas=[metadata]
    )

    print("Count after insert:", collection.count())


def query(user_id: int, question: str, n_results: int = 5) -> list[dict]:
    collection = get_collection(user_id)

    print("Collection name:", _collection_name(user_id))
    print("Collection count:", collection.count())

    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[question],
        n_results=min(n_results, collection.count())
    )

    print("Results:", results)

    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]

    return [{"text": d, "metadata": m} for d, m in zip(docs, metas)]
