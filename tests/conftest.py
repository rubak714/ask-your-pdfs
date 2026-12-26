import hashlib
import math
import re
from pathlib import Path

import pytest

from askpdf.config import Settings
from askpdf.index import Index

SAMPLES = Path(__file__).parent.parent / "samples"


class FakeModels:
    """Stands in for Ollama: hashed bag-of-words embeddings and a scripted reply."""

    def __init__(self):
        self.reply = "The answer. [1]"
        self.prompts = []
        self.embedded = 0
        self.available = []

    def _vector(self, text):
        vector = [0.0] * 256
        for word in re.findall(r"\w+", text.lower()):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1
        norm = math.sqrt(sum(v * v for v in vector)) or 1
        return [v / norm for v in vector]

    def installed(self):
        return self.available

    def embed_documents(self, texts):
        self.embedded += len(texts)
        return [self._vector(t) for t in texts]

    def embed_query(self, text):
        return self._vector(text)

    def chat(self, system, user):
        self.prompts.append(user)
        yield from self.reply


@pytest.fixture
def models():
    return FakeModels()


@pytest.fixture
def settings(tmp_path):
    return Settings(index_dir=tmp_path / "index", embed_model="fake")


@pytest.fixture
def index(settings, models):
    return Index(settings, models)


@pytest.fixture
def folder(tmp_path):
    """A copy of the two text samples, so tests can change the files."""
    target = tmp_path / "pdfs"
    target.mkdir()
    for name in ("employee-handbook.pdf", "dishwasher-manual.pdf"):
        (target / name).write_bytes((SAMPLES / name).read_bytes())
    return target


def write_pdf(path, pages):
    """A small PDF with one string per page. An empty string makes a blank page."""
    from reportlab.pdfgen import canvas

    pdf = canvas.Canvas(str(path), invariant=1)
    for text in pages:
        for n, line in enumerate(text.splitlines()):
            pdf.drawString(72, 760 - 18 * n, line)
        pdf.showPage()
    pdf.save()
    return path
