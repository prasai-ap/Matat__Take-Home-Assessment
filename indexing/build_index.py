
from indexing.load_documents import load_documents
from indexing.chunk_documents import (
    split_into_paragraphs,
    create_chunks,
)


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
            chunk_record = {
                "content": chunk_text,
                "metadata": {
                    "document": document["metadata"]["document"],
                    "language": document["metadata"]["language"],
                    "chunk_id": chunk_id,
                },
            }

            all_chunks.append(chunk_record)

    return all_chunks
