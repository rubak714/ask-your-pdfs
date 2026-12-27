from conftest import SAMPLES

from askpdf import extract
from askpdf.chunk import split_text
from askpdf.extract import read_pages
from askpdf.index import keyword_query, merge_rankings


def test_short_text_is_one_chunk():
    assert split_text("One sentence. Another one.") == ["One sentence. Another one."]
    assert split_text("  \n ") == []


def test_chunks_respect_the_limit_and_keep_every_sentence():
    sentences = [f"Sentence number {n} says something." for n in range(100)]
    chunks = split_text(" ".join(sentences), max_chars=300, overlap_chars=80)
    assert all(len(c) <= 300 for c in chunks)
    assert all(any(s in c for c in chunks) for s in sentences)


def test_neighbouring_chunks_overlap():
    text = " ".join(f"Sentence number {n}." for n in range(50))
    chunks = split_text(text, max_chars=200, overlap_chars=60)
    for left, right in zip(chunks, chunks[1:], strict=False):
        assert right.split(".")[0] in left


def test_text_without_spaces_is_still_split():
    chunks = split_text("x" * 2500, max_chars=900)
    assert "".join(chunks) == "x" * 2500


def test_pages_are_numbered_from_one():
    pages = list(read_pages(SAMPLES / "employee-handbook.pdf"))
    assert [p.number for p in pages] == [1, 2, 3, 4, 5, 6]
    assert "29 days" in pages[1].text
    assert not any(p.ocr for p in pages)


def test_scanned_page_is_read_with_ocr():
    (page,) = read_pages(SAMPLES / "tenant-notice-scan.pdf")
    assert page.ocr
    assert "97 euros" in page.text


def test_ligatures_are_spelled_out(monkeypatch):
    class Page:
        def extract_text(self):
            return "con\ufb01guration \ufb02ags for the o\ufb03cial server"

    class Pictures(list):
        def __init__(self):
            super().__init__([None])

        def close(self):
            pass

    class Reader:
        is_encrypted = False
        pages = [Page()]

    monkeypatch.setattr(extract, "PdfReader", lambda path: Reader())
    monkeypatch.setattr("pypdfium2.PdfDocument", lambda path: Pictures())
    monkeypatch.setattr(extract, "hidden_text", lambda page: [])
    (page,) = read_pages("any.pdf")
    assert page.text == "configuration flags for the official server"


def test_keyword_query_drops_filler_and_quotes_operators():
    assert keyword_query("What does E24 mean?") == '"e24" OR "mean"'
    assert keyword_query('NEAR("a" AND *)') == '"near"'
    assert keyword_query("What is it?") == '"what" OR "is" OR "it"'
    assert keyword_query("???") == ""


def test_merge_prefers_items_both_rankings_agree_on():
    assert merge_rankings([["a", "b", "c"], ["d", "b", "e"]])[0] == "b"
