"""Save the recorded answers about the sample files as one web page that needs no installation.

Run it with: python scripts/build_demo.py some/folder
The answers are real answers of the model from eval/results. The page only shows them again, because
a free web space for files cannot run a language model.
"""

import json
import sys
from pathlib import Path

from askpdf.answer import passage
from askpdf.chunk import split_text
from askpdf.extract import read_pages
from askpdf.highlight import page_with_passage
from askpdf.index import Chunk

ROOT = Path(__file__).parent.parent
RECORDED = ROOT / "eval" / "results" / "qwen3-4b" / "samples.json"


def proof(name: str, number: int, answer: str) -> str:
    """Find the sentence on the cited page that fits the answer best."""
    page = next(p for p in read_pages(ROOT / "samples" / name) if p.number == number)
    return passage(answer, Chunk("", "", name, number, " ".join(split_text(page.text))))


def build(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    entries = []
    for n, item in enumerate(json.loads(RECORDED.read_text(encoding="utf-8"))["answers"]):
        entry = {key: item[key] for key in ("question", "answer", "seconds")}
        if item["cited"]:
            name, page = item["cited"][0]
            sentence = proof(name, page, item["answer"])
            picture = f"page-{n}.webp"
            image = page_with_passage(ROOT / "samples" / name, page, sentence)
            image.save(folder / picture, quality=80)
            entry |= {"file": name, "page": page, "sentence": sentence, "picture": picture}
        entries.append(entry)
    template = Path(__file__).with_name("demo.html").read_text(encoding="utf-8")
    # "<" is written differently, so that no text from a file can end the script early.
    data = json.dumps(entries).replace("<", "\\u003c")
    (folder / "index.html").write_text(template.replace("__ENTRIES__", data), encoding="utf-8")
    print(f"{len(entries)} questions in {folder}")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
