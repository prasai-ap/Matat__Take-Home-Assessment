import re

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
BOUNDARY_RE = re.compile(r"[.!?׃؟][\]}'\"»”’)]*\s+|\n+")


def split_into_paragraphs(text: str) -> list[tuple[str, str]]:
    """Extract paragraphs together with their Markdown heading context."""

    heading_stack = []
    current_section = ""
    current_lines = []
    blocks = []

    def flush():
        nonlocal current_lines

        content = "\n".join(current_lines).strip()

        if content:
            blocks.append((current_section, content))

        current_lines = []

    for line in text.splitlines():
        match = HEADING_RE.match(line)

        if match:
            flush()

            level = len(match.group(1))
            heading = match.group(2).strip()

            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()

            heading_stack.append((level, heading))

            current_section = " > ".join(
                item[1] for item in heading_stack
            )

            current_lines = [line]

        elif not line.strip():
            flush()

        else:
            current_lines.append(line)

    flush()

    return blocks


def split_oversized_paragraph(
    text: str,
    max_chars: int,
) -> list[str]:
    """Split long text at natural boundaries whenever possible."""

    remaining = text.strip()
    pieces = []

    while len(remaining) > max_chars:
        window = remaining[:max_chars]
        lower_bound = int(max_chars * 0.60)

        boundaries = [
            match.end()
            for match in BOUNDARY_RE.finditer(window)
            if match.end() >= lower_bound
        ]

        if boundaries:
            cutoff = boundaries[-1]
        else:
            cutoff = window.rfind(" ", lower_bound)

        if cutoff <= 0:
            cutoff = max_chars

        pieces.append(remaining[:cutoff].strip())
        remaining = remaining[cutoff:].strip()

    if remaining:
        pieces.append(remaining)

    return pieces


def get_overlap_text(text: str, overlap: int) -> str:
    """Extract a trailing phrase without cutting it arbitrarily."""

    if overlap <= 0:
        return ""

    suffix = text[-overlap:]
    boundaries = list(BOUNDARY_RE.finditer(suffix))

    if boundaries:
        return suffix[boundaries[0].end():].strip()

    if " " in suffix:
        return suffix[suffix.find(" ") + 1:].strip()

    return ""


def create_chunks(
    paragraphs: list[tuple[str, str]],
    chunk_size: int = 1200,
    overlap: int = 150,
) -> list[str]:
    """Create heading-aware chunks with controlled overlap."""

    if chunk_size < 200:
        raise ValueError("Chunk size must be at least 200 characters.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size.")

    atoms = []

    for section, paragraph in paragraphs:
        prefix = f"{section}\n\n" if section else ""

        available_size = chunk_size - len(prefix)

        if available_size <= 0:
            raise ValueError("Heading context exceeds chunk size.")

        pieces = split_oversized_paragraph(
            paragraph,
            available_size,
        )

        for piece in pieces:
            atom = prefix + piece if prefix else piece
            atoms.append(atom)

    chunks = []
    current = ""

    for atom in atoms:
        separator = "\n\n" if current else ""
        candidate = current + separator + atom

        if current and len(candidate) > chunk_size:
            previous = current
            chunks.append(previous.strip())

            carry = get_overlap_text(previous, overlap)

            if carry and len(carry) + 2 + len(atom) <= chunk_size:
                current = carry + "\n\n" + atom
            else:
                current = atom

        else:
            current = candidate

    if current.strip():
        chunks.append(current.strip())

    return chunks
