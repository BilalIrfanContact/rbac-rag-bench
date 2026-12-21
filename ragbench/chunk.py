"""How documents are cut into chunks. Colab and the laptop must both use this file.

A chunk is a (start, end) slice of document_text(), so vectors can be saved with two
numbers instead of the text itself.
"""

SIZE = 1500  # characters; stays under bge-small's 512 tokens for nearly all text
OVERLAP = 200


def document_text(title: str | None, content: str | None) -> str:
    """The text that gets chunked. The title appears once, at the start."""
    return f"{title or ''}\n\n{content or ''}".strip()


def chunk_spans(text: str) -> list[tuple[int, int]]:
    """Cover the text with overlapping slices, cutting at a paragraph, line or word."""
    spans: list[tuple[int, int]] = []
    start = 0
    while start < len(text):
        end = min(start + SIZE, len(text))
        if end < len(text):
            for separator in ("\n\n", "\n", ". ", " "):
                # Only look in the second half, so chunks never get tiny.
                cut = text.rfind(separator, start + SIZE // 2, end)
                if cut != -1:
                    end = cut + len(separator)
                    break
        spans.append((start, end))
        if end == len(text):
            break
        start = end - OVERLAP
    return spans
