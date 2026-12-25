"""Split page text into overlapping chunks.

Chunks never cross a page boundary, so every chunk has exactly one page to cite.
"""

import re

MAX_CHARS = 900
OVERLAP_CHARS = 150

_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])|\n+")


def _pieces(text: str, max_chars: int) -> list[str]:
    """Sentences or lines, with anything longer than a chunk cut at spaces."""
    out = []
    for piece in _BOUNDARY.split(text):
        piece = " ".join(piece.split())
        while len(piece) > max_chars:
            cut = piece.rfind(" ", 1, max_chars)
            cut = cut if cut > 0 else max_chars
            out.append(piece[:cut])
            piece = piece[cut:].strip()
        if piece:
            out.append(piece)
    return out


def split_text(
    text: str, max_chars: int = MAX_CHARS, overlap_chars: int = OVERLAP_CHARS
) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    size = 0
    for piece in _pieces(text, max_chars):
        if current and size + len(piece) + 1 > max_chars:
            chunks.append(" ".join(current))
            # Repeat the tail, so a fact on the seam is whole in at least one chunk.
            tail: list[str] = []
            tail_size = 0
            for previous in reversed(current):
                extra = len(previous) + 1
                if tail_size + extra > overlap_chars or tail_size + extra + len(piece) > max_chars:
                    break
                tail.insert(0, previous)
                tail_size += extra
            current, size = tail, tail_size
        current.append(piece)
        size += len(piece) + 1
    if current:
        chunks.append(" ".join(current))
    return chunks
