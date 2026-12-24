"""How documents are cut into chunks. Colab and the laptop must both use this file.

A chunk is a (start, end) slice of document_text(), so vectors can be saved with two
numbers instead of the text itself.
"""

import re
import textwrap

SIZE = 1500  # characters; stays under bge-small's 512 tokens for nearly all text
OVERLAP = 200

HEADER_SIZE = 100  # characters; longer ones push chunks past the 512 tokens
URL = re.compile(r"(\w+://|www\.)[^\s)>\]]+"  # also s3:// and the like)
# Most Slack titles are a channel name. The rest are numbers, file names or whole sentences.
SLACK_CHANNEL = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")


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


def chunk_header(source_type: str, title: str | None, content: str | None) -> str:
    """One line naming the document. The headers technique embeds it in front of every chunk.

    Every Slack document is one thread, so its header is the channel and the thread's first line.
    """
    if source_type == "slack":
        channel = f" #{title}" if SLACK_CHANNEL.fullmatch(title or "") else ""
        # Some threads hold a typed-out \n instead of real line breaks.
        lines = (content or "").replace("\\n", "\n").splitlines()
        header = f"Slack{channel}: {next(filter(str.strip, lines), '')}"
    else:
        header = f"{source_type.replace('_', ' ')}: {title or ''}"
    return textwrap.shorten(URL.sub("", header), HEADER_SIZE, placeholder="")
