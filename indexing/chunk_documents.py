import re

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


def count_tokens(text: str, tokenizer) -> int:
    """Count tokens using the model's tokenizer."""

    return len(tokenizer.encode(text))


def split_oversized_paragraph(
    text: str,
    tokenizer,
    max_tokens: int = 450,
) -> list[str]:
    """Split long paragraphs while preserving their original text."""

    if count_tokens(text, tokenizer) <= max_tokens:
        return [text]

    special_tokens = tokenizer.num_special_tokens_to_add(pair=False)
    token_limit = max_tokens - special_tokens

    pieces = []
    remaining_text = text

    while count_tokens(remaining_text, tokenizer) > max_tokens:

        result = tokenizer(
            remaining_text,
            add_special_tokens=False,
            return_offsets_mapping=True,
        )

        offsets = result["offset_mapping"]
        character_end = offsets[token_limit - 1][1]

        candidate = remaining_text[:character_end]

        boundaries = list(
            re.finditer(r"[.!?؟]\s+", candidate)
        )

        if boundaries:
            split_position = boundaries[-1].end()
        else:
            split_position = character_end

        if split_position <= 0:
            raise ValueError("Unable to split paragraph safely.")

        piece = remaining_text[:split_position]
        pieces.append(piece)

        remaining_text = remaining_text[split_position:]

    if remaining_text:
        pieces.append(remaining_text)

    return pieces


def create_chunks(
    paragraphs: list[str],
    tokenizer,
    target_size: int = 350,
    max_size: int = 450,
    overlap_tokens: int = 50,
) -> list[str]:
    """Create chunks with overlap while respecting token limits."""

    if target_size + overlap_tokens > max_size:
        raise ValueError(
            "Target size plus overlap cannot exceed maximum size."
        )

    base_chunks = []
    current_chunk = ""

    # First, create chunks without overlap.
    for paragraph in paragraphs:

        smaller_pieces = split_oversized_paragraph(
            paragraph,
            tokenizer,
            max_tokens=target_size,
        )

        for piece in smaller_pieces:

            if not current_chunk:
                current_chunk = piece
                continue

            candidate = current_chunk + "\n\n" + piece

            if count_tokens(candidate, tokenizer) <= target_size:
                current_chunk = candidate
            else:
                base_chunks.append(current_chunk)
                current_chunk = piece

    if current_chunk:
        base_chunks.append(current_chunk)

    # Then, add overlap from the previous base chunk.
    final_chunks = []

    for index, chunk in enumerate(base_chunks):

        if index == 0:
            final_chunks.append(chunk)
            continue

        current_overlap_size = overlap_tokens

        overlap = get_overlap_text(
            base_chunks[index - 1],
            tokenizer,
            current_overlap_size,
        )

        final_chunk = overlap + "\n\n" + chunk

        while count_tokens(final_chunk, tokenizer) > max_size:

            current_overlap_size -= 5

            if current_overlap_size <= 0:
                raise ValueError(
                    "Unable to fit chunk within maximum size."
                )

            overlap = get_overlap_text(
                base_chunks[index - 1],
                tokenizer,
                current_overlap_size,
            )

            final_chunk = overlap + "\n\n" + chunk

        final_chunks.append(final_chunk)

    return final_chunks

def get_overlap_text(
    text: str,
    tokenizer,
    overlap_tokens: int = 50,
) -> str:
    """Extract the final tokens of a chunk using original text offsets."""

    result = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
    )

    offsets = result["offset_mapping"]

    if not offsets:
        return ""

    start_position = offsets[
        max(0, len(offsets) - overlap_tokens)
    ][0]

    return text[start_position:]