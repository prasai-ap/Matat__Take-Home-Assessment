def split_into_paragraphs(text: str) -> list[str]:
    """Split document text while preserving Markdown heading context."""

    sections = text.split("\n\n")

    paragraphs = []
    current_heading = ""

    for section in sections:
        section = section.strip()

        if not section:
            continue

        if section.startswith("#"):
            current_heading = section
            continue

        if current_heading:
            paragraph = f"{current_heading}\n{section}"
        else:
            paragraph = section

        paragraphs.append(paragraph)

    return paragraphs