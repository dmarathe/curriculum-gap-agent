"""Gemini embeddings helper (free tier) used for both ingestion and querying.

Uses the google-genai SDK's embed_content with the text-embedding-004 model.
Embeddings are computed here and passed explicitly to ChromaDB, so the Chroma
collection does not need its own embedding function registered.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load the API key from backend/.env regardless of where this is invoked from.
_BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(_BACKEND_DIR / ".env")

EMBED_MODEL = "gemini-embedding-001"

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError("GOOGLE_API_KEY is not set (see backend/.env).")
        _client = genai.Client(api_key=api_key)
    return _client


def _embed(texts: list[str], task_type: str) -> list[list[float]]:
    if not texts:
        return []
    client = _get_client()
    response = client.models.embed_content(
        model=EMBED_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(task_type=task_type),
    )
    return [list(e.values) for e in response.embeddings]


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed corpus passages for storage."""
    return _embed(texts, task_type="RETRIEVAL_DOCUMENT")


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    return _embed([text], task_type="RETRIEVAL_QUERY")[0]
