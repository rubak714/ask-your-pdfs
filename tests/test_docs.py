"""The numbers in the documents must be the measured ones."""

import importlib.util
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).parent.parent


def test_the_results_page_the_picture_and_the_readme_are_up_to_date():
    spec = importlib.util.spec_from_file_location("report", ROOT / "scripts" / "report.py")
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    old = [p.name for p, new in report.outputs().items() if p.read_text("utf-8") != new]
    assert not old, "run: python scripts/report.py"


def anchors(path):
    """The names GitHub gives to the headings of a document."""
    headings = re.findall(r"^#+ (.+)$", path.read_text("utf-8"), re.MULTILINE)
    return {re.sub(r"[^\w\- \ufe0f]", "", h.lower()).replace(" ", "-") for h in headings}


def test_every_link_in_the_documents_leads_somewhere():
    dead = []
    for doc in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]:
        text = doc.read_text("utf-8")
        links = re.findall(r"\]\(([^)\s]+)\)", text)
        for link in links + re.findall(r'(?:href|src)="([^"]+)"', text):
            if "://" in link:
                continue
            name, _, anchor = unquote(link).partition("#")
            target = (doc.parent / name).resolve() if name else doc
            if not target.exists() or (anchor and anchor not in anchors(target)):
                dead.append(f"{doc.name}: {link}")
    assert not dead


def test_the_tables_of_the_readme_are_equally_wide():
    text = (ROOT / "README.md").read_text("utf-8")
    tables = re.findall(r"<table>\n<tr>(.+)</tr>", text)
    assert tables
    for head in tables:
        assert sum(map(int, re.findall(r'<th width="(\d+)">', head))) == 840, head
    assert "| ---" not in text and "|---" not in text


def test_no_picture_in_the_readme_comes_from_another_website():
    text = (ROOT / "README.md").read_text("utf-8")
    pictures = re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", text)
    assert [p for p in pictures if "://" in p and "github.com/rubak714" not in p] == []
