"""How much does keyword search lose if a PDF's joined letters stay as they are?

Many PDFs store "file" with one character for "fi". This builds the keyword index of the
Apache manual twice, as it is and with the letters spelled out, and asks the same questions.
"""

import re
import sqlite3
from pathlib import Path

from pypdf import PdfReader

from askpdf.chunk import split_text
from askpdf.evaluate import load_questions
from askpdf.extract import LIGATURES
from askpdf.index import keyword_query

MANUAL = Path("eval/corpus/httpd-docs-2.4.33.en.pdf")


def first_right(db: sqlite3.Connection, question) -> int | None:
    rows = db.execute(
        "SELECT page FROM chunks WHERE chunks MATCH ? ORDER BY rank LIMIT 10",
        (keyword_query(question.question),),
    )
    return next((n for n, (page,) in enumerate(rows, start=1) if page in question.pages), None)


def main() -> None:
    raw = [page.extract_text() for page in PdfReader(MANUAL).pages]
    joined = sum(len(re.findall("\ufb01le", text)) for text in raw)
    plain = sum(len(re.findall("file", text)) for text in raw)
    print(f'"file" is stored with a joined letter {joined} times, and spelled out {plain} times')
    for label, pages in (
        ("as stored", raw),
        ("spelled out", [t.translate(LIGATURES) for t in raw]),
    ):
        db = sqlite3.connect(":memory:")
        db.execute(
            "CREATE VIRTUAL TABLE chunks USING fts5(page UNINDEXED, text, "
            "tokenize='porter unicode61')"
        )
        for number, text in enumerate(pages, start=1):
            db.executemany(
                "INSERT INTO chunks VALUES (?, ?)", [(number, t) for t in split_text(text)]
            )
        for name in ("httpd-holdout", "httpd"):
            questions = [q for q in load_questions(Path(f"eval/{name}.jsonl")) if q.answerable]
            ranks = [first_right(db, q) for q in questions]
            top = [sum(r is not None and r <= k for r in ranks) for k in (1, 3, 5)]
            print(f"{label:12} {name:14} right page first, top 3, top 5: {top} of {len(ranks)}")


if __name__ == "__main__":
    main()
