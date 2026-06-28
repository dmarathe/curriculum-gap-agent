"""Build the ChromaDB index from the curriculum corpus.

Run from the backend directory:

    ../.venv/bin/python -m rag.ingest

Each corpus file is split into standard "blocks" (separated by `---`). Each
block becomes one document, tagged with its region (derived from the filename)
so the planner can retrieve standards for the teacher's selected region.
"""

from pathlib import Path

from rag.embeddings import embed_documents
from rag.store import COLLECTION_NAME, FILE_REGION, get_client

_RAG_DIR = Path(__file__).resolve().parent
CORPUS_DIR = _RAG_DIR / "corpus"


def _region_for(filename: str) -> str:
    for prefix, region in FILE_REGION.items():
        if filename.startswith(prefix):
            return region
    return "unknown"


def _parse_blocks(text: str) -> list[str]:
    blocks = [b.strip() for b in text.split("---")]
    cleaned = []
    for block in blocks:
        if not block:
            continue
        # Skip the file header / descriptive intro blocks.
        if block.startswith("#") or "Each block below" in block:
            continue
        cleaned.append(" ".join(block.split()))
    return cleaned


def build_index() -> int:
    client = get_client()
    # Rebuild from scratch for a deterministic, reproducible index.
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
    )

    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict] = []

    for path in sorted(CORPUS_DIR.glob("*.md")):
        region = _region_for(path.name)
        blocks = _parse_blocks(path.read_text(encoding="utf-8"))
        for i, block in enumerate(blocks):
            ids.append(f"{path.stem}-{i}")
            documents.append(block)
            metadatas.append({"region": region, "source": path.name})

    if not documents:
        print("No documents found in corpus.")
        return 0

    print(f"Embedding {len(documents)} standards...")
    embeddings = embed_documents(documents)
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )
    print(f"Indexed {collection.count()} standards into '{COLLECTION_NAME}'.")
    return collection.count()


if __name__ == "__main__":
    build_index()
