
import json
from pathlib import Path

import faiss
from sentence_transformers import SentenceTransformer

from indexing.load_documents import load_documents
from indexing.chunk_documents import (
    split_into_paragraphs,
    create_chunks,
)


MODEL_NAME = "dicta-il/neodictabert-bilingual-embed"


def prepare_chunks(documents_dir: str, tokenizer) -> list[dict]:
    """Load documents and prepare text chunks with metadata."""

    documents = load_documents(documents_dir)
    all_chunks = []

    for document in documents:
        paragraphs = split_into_paragraphs(document["content"])

        chunks = create_chunks(
            paragraphs=paragraphs,
            tokenizer=tokenizer,
            target_size=350,
            max_size=450,
            overlap_tokens=50,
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
        trust_remote_code=True,
    )

    print("Preparing document chunks...")

    chunks = prepare_chunks(documents_dir, model.tokenizer)

    if not chunks:
        raise ValueError("No document chunks were generated.")

    print(f"Prepared {len(chunks)} chunks.")

    print("Generating embeddings...")

    texts = [chunk["content"] for chunk in chunks]

    embeddings = model.encode_document(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    embeddings = embeddings.astype("float32")

    print("Building FAISS index...")

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    index_path = output_path / "index.faiss"
    metadata_path = output_path / "metadata.json"

    print("Saving index and metadata...")

    faiss.write_index(index, str(index_path))

    metadata = {
        "embedding_model": MODEL_NAME,
        "embedding_dimension": dimension,
        "total_chunks": len(chunks),
        "chunks": chunks,
    }

    with metadata_path.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)

    print("\nIndex built successfully!")
    print(f"Total vectors: {index.ntotal}")
    print(f"Vector dimensions: {dimension}")
    print(f"Index saved: {index_path}")
    print(f"Metadata saved: {metadata_path}")


if __name__ == "__main__":
    build_index()
