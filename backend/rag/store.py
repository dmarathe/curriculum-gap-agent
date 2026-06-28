"""ChromaDB access for the curriculum standards index."""

from pathlib import Path

import chromadb

_RAG_DIR = Path(__file__).resolve().parent
CHROMA_PATH = _RAG_DIR / "chroma"
COLLECTION_NAME = "curriculum_standards"

# Map corpus filename prefixes to region keys used by the app/UI.
FILE_REGION = {
    "ncert": "ncert",
    "common_core": "common_core",
}


def get_client() -> chromadb.ClientAPI:
    CHROMA_PATH.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(CHROMA_PATH))


def get_collection(client: chromadb.ClientAPI | None = None):
    client = client or get_client()
    # No embedding function: we always pass embeddings explicitly.
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
