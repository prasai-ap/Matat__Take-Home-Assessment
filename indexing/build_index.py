
import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from indexing.load_documents import load_documents
from indexing.chunk_documents import (
    split_into_paragraphs,
    create_chunks,
)


MODEL_NAME = "dicta-il/neodictabert-bilingual-embed"
MODEL_REVISION = "1da86250a8021a7f7c3e427defbd9604fdb16c25"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150


def prepare_chunks(documents_dir: str) -> list[dict]:
    """Load documents and prepare text chunks with metadata."""

    documents = load_documents(documents_dir)
    all_chunks = []

    for document in documents:
        paragraphs = split_into_paragraphs(document["content"])

        chunks = create_chunks(
            paragraphs=paragraphs,
            chunk_size=CHUNK_SIZE,
            overlap=CHUNK_OVERLAP,
        )

        for chunk_id, chunk_text in enumerate(chunks):
            all_chunks.append({
                "content": chunk_text,
                "metadata": {
                    "document": document["metadata"]["document"],
                    "language": document["metadata"]["language"],
                    "chunk_id": chunk_id,
                },
            })

    return all_chunks


def build_index(
    documents_dir: str = "documents",
    output_dir: str = "vector_store",
) -> None:
    """Generate embeddings and save the FAISS index and metadata."""

    print("Loading embedding model...")

    model = SentenceTransformer(
        MODEL_NAME,
        revision=MODEL_REVISION,
        trust_remote_code=True,
        device="cpu",
    )

    print("Preparing document chunks...")

    chunks = prepare_chunks(documents_dir)

    if not chunks:
        raise ValueError("No document chunks were generated.")

    print(f"Prepared {len(chunks)} chunks.")

    texts = [chunk["content"] for chunk in chunks]

    print("Generating embeddings...")

    embeddings = model.encode_document(
        texts,
        batch_size=16,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    embeddings = np.asarray(embeddings, dtype=np.float32)

    if embeddings.ndim != 2:
        raise ValueError("Expected embeddings to be a 2D array.")

    if not np.isfinite(embeddings).all():
        raise ValueError("Embeddings contain invalid numeric values.")

    print("Building FAISS index...")

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    index_path = output_path / "index.faiss"
    metadata_path = output_path / "metadata.json"

    metadata = {
        "embedding_model": MODEL_NAME,
        "embedding_revision": MODEL_REVISION,
        "embedding_dimension": dimension,
        "similarity_metric": "cosine_ip_normalized",
        "chunking": {
            "chunk_size": CHUNK_SIZE,
            "overlap": CHUNK_OVERLAP,
        },
        "total_chunks": len(chunks),
        "chunks": chunks,
    }

    print("Saving index and metadata...")

    faiss.write_index(index, str(index_path))

    with metadata_path.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)

    print("\nIndex built successfully!")
    print(f"Total vectors: {index.ntotal}")
    print(f"Vector dimensions: {dimension}")
    print(f"Index saved: {index_path}")
    print(f"Metadata saved: {metadata_path}")


if __name__ == "__main__":
    build_index()
