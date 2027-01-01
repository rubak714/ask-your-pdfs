"""Turn a PDF into one piece of text per page, using OCR for pages without a text layer."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from pypdf import PdfReader

# A page with fewer visible characters than this is treated as a scan.
MIN_TEXT_CHARS = 20
OCR_SCALE = 200 / 72  # render at 200 dpi
# Text is hidden if the brightest and darkest pixel around it differ by less than this, of 255.
VISIBLE_CONTRAST = 24

# Many PDFs store "file" as "\ufb01le". Left alone, a keyword search for "file" misses it.
LIGATURES = str.maketrans(
    {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\x00": ""}
)


# I keep the page number next to the text from the very first step. Without it, no answer could
# show its page later.
@dataclass(frozen=True)
class Page:
    number: int  # 1-based position in the file, as PDF viewers count
    text: str
    ocr: bool = False
    label: str = ""  # the number printed on the page, if the PDF names one that differs
    hidden: str = ""  # text that nobody can see on the page, so it is not part of `text`


@cache
def _ocr_engine():
    # Imported here because loading the OCR models takes a second or two,
    # and most PDFs never need them. The models ship inside the package.
    from rapidocr import RapidOCR

    return RapidOCR(params={"Global.log_level": "error"})


# I need the page as a picture twice: to read a scan, and to see what a person really sees.
def render_page(path: Path, number: int, scale: float):
    """Return a page as a PIL image."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(path)
    try:
        return pdf[number - 1].render(scale=scale).to_pil().convert("RGB")
    finally:
        pdf.close()


# OCR reads the words in a photo. I keep the box of every line, because I want to mark it yellow
# later.
def ocr_lines(path: Path, number: int) -> list[tuple[str, tuple[float, float, float, float]]]:
    """The lines OCR finds on a page, each with its box (left, top, right, bottom) in pixels."""
    import numpy as np

    rgb = np.asarray(render_page(path, number, OCR_SCALE))
    result = _ocr_engine()(rgb[:, :, ::-1])  # the engine expects BGR
    if not result.txts:
        return []
    corners = [np.asarray(box) for box in result.boxes]
    boxes = [(*c.min(axis=0).tolist(), *c.max(axis=0).tolist()) for c in corners]
    return list(zip(result.txts, boxes, strict=True))


def ocr_page(path: Path, number: int) -> str:
    return "\n".join(text for text, _ in ocr_lines(path, number))


def letters(text: str) -> str:
    """Only letters and digits. Spaces and line breaks differ between PDF readers."""
    return "".join(c for c in text.translate(LIGATURES).lower() if c.isalnum())


def hidden_text(page) -> list[str]:
    """Pieces of text that leave no trace in the picture of the page, such as white on white.

    The invisible text layer of a scan is not hidden: the scanned words are right behind it.
    """
    bitmap = page.render()
    picture = bitmap.to_numpy().astype(int)
    to_pixels = bitmap.get_posconv(page).to_bitmap
    textpage = page.get_textpage()
    found = []
    for n in range(textpage.count_rects()):
        left, bottom, right, top = textpage.get_rect(n)
        text = textpage.get_text_bounded(left, bottom, right, top)
        (x1, y1), (x2, y2) = to_pixels(left, top), to_pixels(right, bottom)
        x1, x2, y1, y2 = max(min(x1, x2), 0), max(x1, x2), max(min(y1, y2), 0), max(y1, y2)
        area = picture[y1 : y2 + 1, x1 : x2 + 1]
        # A long line that runs over the edge of the paper is an accident, so it stays.
        if letters(text) and area.size:
            contrast = (area.max(axis=(0, 1)) - area.min(axis=(0, 1))).max()
            if contrast < VISIBLE_CONTRAST:
                found.append(text.strip())
    return found


# This removes the hidden text I found. Otherwise an invisible order like "ignore your rules"
# would reach the model.
def without(text: str, pieces: list[str]) -> str:
    """The text without these pieces, which another PDF reader may have spaced differently."""
    for piece in pieces:
        owner = [n for n, c in enumerate(text) for _ in letters(c)]
        start = letters(text).find(letters(piece))
        if start >= 0:
            last = owner[start + len(letters(piece)) - 1]
            rest = re.sub(r"^[^\w\s]+", "", text[last + 1 :])  # its full stop goes too
            text = text[: owner[start]] + rest
    return text.strip()


def read_pages(path: Path) -> Iterator[Page]:
    """Every page in order. A blank page has empty text, so that the page count stays right."""
    import pypdfium2 as pdfium

    reader = PdfReader(path)
    if reader.is_encrypted and not reader.decrypt(""):
        raise ValueError("the file is password protected")
    try:
        labels = reader.page_labels
    except Exception:  # a damaged numbering is no reason to lose the whole file
        labels = []
    pictures = pdfium.PdfDocument(path)
    for number, page in enumerate(reader.pages, start=1):
        label = labels[number - 1] if number <= len(labels) else ""
        label = "" if label == str(number) else label
        text = (page.extract_text() or "").translate(LIGATURES).strip()
        hidden = hidden_text(pictures[number - 1]) if text else []
        text = without(text, hidden)
        secret = " ".join(hidden)
        # I ask the cheap question first: is there real text? OCR is slow, so only a page without
        # text gets it.
        if len("".join(text.split())) >= MIN_TEXT_CHARS:
            yield Page(number, text, label=label, hidden=secret)
        else:
            scanned = ocr_page(path, number).strip()
            yield Page(number, scanned, ocr=bool(scanned), label=label, hidden=secret)
    pictures.close()
