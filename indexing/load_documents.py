from pathlib import Path


def load_documents(documents_dir: str) -> list[dict]:
    """
    Load Markdown documents and preserve their metadata.

    Args:
        documents_dir: Path to the directory containing Markdown files.

    Returns:
        A list of dictionaries containing document content and metadata.
    """

    documents = []

    directory = Path(documents_dir)

    for file_path in sorted(directory.glob("*.md")):
        content = file_path.read_text(encoding="utf-8")

        language = file_path.name.split("_")[0]

        document = {
            "content": content,
            "metadata": {
                "document": file_path.name,
                "language": language,
            },
        }

        documents.append(document)

    return documents
