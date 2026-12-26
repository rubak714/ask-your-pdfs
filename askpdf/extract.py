"""Turn a PDF into one piece of text per page, using OCR for pages without a text layer."""

from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from pypdf import PdfReader

# A page with fewer visible characters than this is treated as a scan.
MIN_TEXT_CHARS = 20
OCR_SCALE = 200 / 72  # render at 200 dpi

# Many PDFs store "file" as "\ufb01le". Left alone, a keyword search for "file" misses it.
LIGATURES = str.maketrans(
    {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\x00": ""}
)


@dataclass(frozen=True)
class Page:
    number: int  # 1-based position in the file, as PDF viewers count
    text: str
    ocr: bool = False
    label: str = ""  # the number printed on the page, if the PDF names one that differs


@cache
def _ocr_engine():
    # Imported here because loading the OCR models takes a second or two,
    # and most PDFs never need them. The models ship inside the package.
    from rapidocr import RapidOCR

    return RapidOCR(params={"Global.log_level": "error"})


def render_page(path: Path, number: int, scale: float):
    """Return a page as a PIL image."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(path)
    try:
        return pdf[number - 1].render(scale=scale).to_pil().convert("RGB")
    finally:
        pdf.close()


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


def read_pages(path: Path) -> Iterator[Page]:
    """Every page in order. A blank page has empty text, so that the page count stays right."""
    reader = PdfReader(path)
    if reader.is_encrypted and not reader.decrypt(""):
        raise ValueError("the file is password protected")
    try:
        labels = reader.page_labels
    except Exception:  # a damaged numbering is no reason to lose the whole file
        labels = []
    for number, page in enumerate(reader.pages, start=1):
        label = labels[number - 1] if number <= len(labels) else ""
        label = "" if label == str(number) else label
        text = (page.extract_text() or "").translate(LIGATURES).strip()
        if len("".join(text.split())) >= MIN_TEXT_CHARS:
            yield Page(number, text, label=label)
        else:
            scanned = ocr_page(path, number).strip()
            yield Page(number, scanned, ocr=bool(scanned), label=label)
