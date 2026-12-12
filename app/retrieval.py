
import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


MODEL_NAME = "dicta-il/neodictabert-bilingual-embed"
MODEL_REVISION = "1da86250a8021a7f7c3e427defbd9604fdb16c25"


class Retriever:
    """Retrieve relevant document passages using FAISS."""

    def __init__(self, vector_store_dir: str = "vector_store"):
        vector_store_path = Path(vector_store_dir)

        index_path = vector_store_path / "index.faiss"
        metadata_path = vector_store_path / "metadata.json"

        if not index_path.exists() or not metadata_path.exists():
            raise FileNotFoundError(
                "FAISS index or metadata file is missing. "
                "Run the indexing pipeline first."
            )

        with metadata_path.open("r", encoding="utf-8") as file:
            self.metadata = json.load(file)

        if self.metadata["embedding_model"] != MODEL_NAME:
            raise ValueError(
                "The saved index was created using a different embedding model."
            )

        if self.metadata["embedding_revision"] != MODEL_REVISION:
            raise ValueError(
                "The saved index was created using a different model revision."
            )

        print("Loading embedding model...")

        self.model = SentenceTransformer(
            MODEL_NAME,
            revision=MODEL_REVISION,
            trust_remote_code=True,
            device="cpu",
        )

        print("Loading FAISS index...")

        self.index = faiss.read_index(str(index_path))

        if self.index.ntotal != len(self.metadata["chunks"]):
            raise ValueError(
                "FAISS index and metadata contain different numbers of chunks."
            )

        if self.index.d != self.metadata["embedding_dimension"]:
            raise ValueError(
                "FAISS index and metadata dimensions do not match."
            )

        print(f"Loaded index from: {index_path.resolve()}")
        print(f"Total vectors: {self.index.ntotal}")
        print("Retriever initialized successfully.")

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        """Return the most relevant document passages."""

        if not query.strip():
            raise ValueError("Query cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        query_embedding = self.model.encode_query(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        query_embedding = np.asarray(
            query_embedding,
            dtype=np.float32,
        )

        if query_embedding.shape[1] != self.index.d:
            raise ValueError(
                "Query embedding dimension does not match FAISS index."
            )

        number_of_results = min(top_k, self.index.ntotal)

        scores, indices = self.index.search(
            query_embedding,
            number_of_results,
        )

        results = []

        for score, index_position in zip(scores[0], indices[0]):
            if index_position == -1:
                continue

            chunk = self.metadata["chunks"][int(index_position)]

            results.append({
                "content": chunk["content"],
                "metadata": chunk["metadata"],
                "score": float(score),
            })

        return results
