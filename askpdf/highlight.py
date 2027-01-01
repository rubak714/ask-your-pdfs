"""Mark a passage on the picture of its page, so that the proof is easy to find."""

from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageChops, ImageDraw

from .extract import OCR_SCALE, letters, ocr_lines

SCALE = 2
YELLOW = (255, 221, 64)

Box = tuple[float, float, float, float]  # left, top, right, bottom in pixels


# The passage comes from one PDF reader and the boxes from another. I compare only letters and
# digits, because the two do not agree on spaces.
def locate(units: list[tuple[str, Box]], passage: str) -> list[Box]:
    """The boxes of the units, characters or OCR lines, that together spell the passage."""
    text, owner = "", []
    for number, (content, _) in enumerate(units):
        spelled = letters(content)
        text += spelled
        owner += [number] * len(spelled)
    wanted = letters(passage)
    start = text.find(wanted) if wanted else -1
    if start < 0:
        return []
    return [units[n][1] for n in dict.fromkeys(owner[start : start + len(wanted)])]


# Without this, every letter would get its own small yellow box.
def join_lines(boxes: list[Box]) -> list[Box]:
    """Join neighbouring characters into one bar per line."""
    lines: list[Box] = []
    for left, top, right, bottom in boxes:
        if lines:
            a, b, c, d = lines[-1]
            overlap = min(d, bottom) - max(b, top)
            if overlap > 0.3 * min(d - b, bottom - top) and left >= a:
                lines[-1] = (a, min(b, top), max(c, right), max(d, bottom))
                continue
        lines.append((left, top, right, bottom))
    return lines


def _text_units(page, bitmap) -> list[tuple[str, Box]]:
    to_pixels = bitmap.get_posconv(page).to_bitmap
    textpage = page.get_textpage()
    units = []
    for n in range(textpage.count_chars()):
        left, bottom, right, top = textpage.get_charbox(n)
        (x1, y1), (x2, y2) = to_pixels(left, top), to_pixels(right, bottom)
        box = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
        units.append((textpage.get_text_range(n, 1), box))
    return units


def page_with_passage(path: Path, number: int, passage: str) -> Image.Image:
    """The page as a picture. The passage is marked if it can be found."""
    pdf = pdfium.PdfDocument(path)
    try:
        page = pdf[number - 1]
        bitmap = page.render(scale=SCALE)
        image = bitmap.to_pil().convert("RGB")
        units = _text_units(page, bitmap) if passage else []
    finally:
        pdf.close()
    # No characters means the page is a photo. Then I ask OCR where the words are.
    if passage and not units:
        shrink = SCALE / OCR_SCALE
        units = [(t, tuple(v * shrink for v in box)) for t, box in ocr_lines(path, number)]
    marks = Image.new("RGB", image.size, "white")
    draw = ImageDraw.Draw(marks)
    for left, top, right, bottom in join_lines(locate(units, passage)):
        draw.rectangle((left - 3, top - 3, right + 3, bottom + 3), fill=YELLOW)
    # Multiply works like a real marker: white turns yellow, black text stays black.
    return ImageChops.multiply(image, marks)
