"""The index: Chroma holds the embeddings, SQLite holds keywords and the list of files.

A search runs both ways and merges the two rankings. Embeddings find paraphrases,
keywords find exact names, codes and error messages.
"""

import hashlib
import re
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import chromadb
from chromadb.config import Settings as ChromaSettings

from .chunk import split_text
from .config import Settings
from .extract import read_pages
from .models import ModelError, OllamaModels

Mode = Literal["hybrid", "vector", "keyword"]

BATCH = 32  # chunks per request to the embedding model
STORE_BATCH = 1000  # Chroma refuses very large writes
# More chunks would give the model more to read, but also more wrong text, and every answer would
# take longer.
TOP_K = 5  # chunks handed to the chat model for each question
RRF_K = 60  # the usual constant for reciprocal rank fusion
CANDIDATES = 30  # how deep each ranking goes before merging

# Words like "the" are on every page. They say nothing about the right page, so I ignore them.
_STOPWORDS = frozenset(
    "a an and any are as at be but by can do does did for from had has have how i if in into is it "
    "its me my of on or our should so than that the their them then there these they this to was "
    "we were what when where which who whom why will with would you your".split()
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS files (
    path TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT NOT NULL,
    pages INTEGER NOT NULL, ocr_pages INTEGER NOT NULL, chunks INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY, path TEXT NOT NULL, name TEXT NOT NULL,
    page INTEGER NOT NULL, text TEXT NOT NULL, label TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS chunks_path ON chunks (path);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    id UNINDEXED, text, tokenize = 'porter unicode61'
);
"""


Progress = Callable[[str, int, int], None]  # file name, chunks done, chunks in total


def no_progress(name: str, done: int, total: int) -> None:
    pass


# Asking an empty index would always give "not found". I say what is really wrong instead.
class IndexNotReady(RuntimeError):
    """The index is missing, empty, or built with another embedding model."""


# One piece of text with its file and its page. Every source in an answer is one of these.
@dataclass(frozen=True)
class Chunk:
    id: str
    path: str
    name: str
    page: int
    text: str
    label: str = ""

    @property
    def place(self) -> str:
        """Where to look: PDF viewers count from the first sheet, books often do not."""
        printed = f" (printed as {self.label})" if self.label else ""
        return f"page {self.page}{printed}"


# I count what happened, so the person sees that a file was skipped and why.
@dataclass
class IndexReport:
    added: int = 0
    unchanged: int = 0
    removed: int = 0
    failed: int = 0
    copies: int = 0


# The fingerprint of a file. If it did not change, I can skip the slow work.
def _sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def useful_words(text: str) -> list[str]:
    """Lower-case words without filler. If there is only filler, all of it."""
    words = re.findall(r"\w+", text.lower())
    return [w for w in words if w not in _STOPWORDS] or words


def keyword_query(question: str) -> str:
    """Build an FTS5 query. Quoting each word keeps FTS operators in a question harmless."""
    return " OR ".join(f'"{w}"' for w in dict.fromkeys(useful_words(question)))


# Why positions and not scores? The two searches count in different units, like metres and kilos.
# A place in a list means the same in both. A chunk that is high in both lists wins.
def merge_rankings(rankings: list[list[str]]) -> list[str]:
    """Reciprocal rank fusion: score by position only, so the two scales never mix."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1 / (RRF_K + rank)
    return sorted(scores, key=scores.__getitem__, reverse=True)


# This class is the memory of the project. It reads files in, and it finds chunks again.
class Index:
    def __init__(self, settings: Settings, models: OllamaModels):
        self.settings = settings
        self.models = models
        settings.index_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = settings.index_dir / "index.sqlite3"
        client = chromadb.PersistentClient(
            path=str(settings.index_dir / "chroma"),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.vectors = client.get_or_create_collection(
            "chunks",
            configuration={"hnsw": {"space": "cosine"}},
            embedding_function=None,  # Ollama makes the embeddings, not Chroma
        )
        with self._db() as db:
            db.executescript(_SCHEMA)
            if "label" not in [row["name"] for row in db.execute("PRAGMA table_info(chunks)")]:
                # An index from before printed page numbers were stored.
                db.execute("ALTER TABLE chunks ADD COLUMN label TEXT NOT NULL DEFAULT ''")

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        # One connection per use, because the web server calls from several threads.
        db = sqlite3.connect(self.db_path)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    # Building

    # Numbers from two embedding models cannot be compared. Mixed together, the search would be
    # wrong without any error, so I stop early.
    def _check_model(self, claim: bool) -> None:
        with self._db() as db:
            row = db.execute("SELECT value FROM meta WHERE key = 'embed_model'").fetchone()
            if row is None and claim:
                db.execute(
                    "INSERT INTO meta VALUES ('embed_model', ?)", (self.settings.embed_model,)
                )
        if row is not None and row["value"] != self.settings.embed_model:
            raise IndexNotReady(
                f"This index was built with '{row['value']}', not '{self.settings.embed_model}'. "
                f"Delete {self.settings.index_dir} and index again."
            )

    def files(self) -> list[sqlite3.Row]:
        with self._db() as db:
            return db.execute("SELECT * FROM files ORDER BY path").fetchall()

    def find_file(self, name: str) -> str:
        """The path of an indexed file, from any part of its name."""
        rows = [r for r in self.files() if name.lower() in r["name"].lower()]
        exact = [r for r in rows if r["name"].lower() == name.lower()]
        if len(exact or rows) != 1:
            names = ", ".join(r["name"] for r in rows or self.files())
            raise ValueError(f"'{name}' does not name exactly one file. Choose from: {names}")
        return (exact or rows)[0]["path"]

    # A chunk lives in three places. I remove it from all three, or an old answer could come back.
    def remove_file(self, path: str) -> None:
        self.vectors.delete(where={"path": path})
        with self._db() as db:
            db.execute(
                "DELETE FROM chunks_fts WHERE id IN (SELECT id FROM chunks WHERE path = ?)", (path,)
            )
            db.execute("DELETE FROM chunks WHERE path = ?", (path,))
            db.execute("DELETE FROM files WHERE path = ?", (path,))

    def add_file(
        self, path: Path, digest: str, progress: Progress = no_progress
    ) -> tuple[int, int, int, dict[int, str]]:
        key = str(path)
        chunks: list[Chunk] = []
        pages = ocr_pages = 0
        hidden = {}
        prefix = hashlib.sha256(key.encode()).hexdigest()[:12]
        for page in read_pages(path):
            pages += 1
            ocr_pages += page.ocr
            if page.hidden:
                hidden[page.number] = page.hidden
            for n, text in enumerate(split_text(page.text)):
                chunks.append(
                    Chunk(
                        f"{prefix}-{page.number}-{n}", key, path.name, page.number, text, page.label
                    )
                )
        if not chunks:
            raise ValueError("no text found")
        # The slow part comes first. If it fails or is interrupted, the index has not changed yet.
        embeddings = []
        for start in range(0, len(chunks), BATCH):
            embeddings += self.models.embed_documents(
                [c.text for c in chunks[start : start + BATCH]]
            )
            progress(path.name, len(embeddings), len(chunks))
        self.remove_file(key)
        for start in range(0, len(chunks), STORE_BATCH):
            batch = slice(start, start + STORE_BATCH)
            self.vectors.add(
                ids=[c.id for c in chunks[batch]],
                embeddings=embeddings[batch],
                metadatas=[{"path": key} for _ in chunks[batch]],
            )
        # The file row is written last, so an interrupted run indexes the file again next time.
        with self._db() as db:
            db.executemany(
                "INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?)",
                [(c.id, c.path, c.name, c.page, c.text, c.label) for c in chunks],
            )
            db.executemany("INSERT INTO chunks_fts VALUES (?, ?)", [(c.id, c.text) for c in chunks])
            db.execute(
                "INSERT INTO files VALUES (?, ?, ?, ?, ?, ?)",
                (key, path.name, digest, pages, ocr_pages, len(chunks)),
            )
        return pages, ocr_pages, len(chunks), hidden

    def sync(
        self,
        target: Path,
        log: Callable[[str], None] = lambda _: None,
        progress: Progress = no_progress,
    ) -> IndexReport:
        """Index a PDF or a folder. Unchanged files are skipped, deleted ones are removed."""
        target = target.resolve()
        if not target.exists():
            raise FileNotFoundError(f"No such file or folder: {target}")
        self._check_model(claim=True)
        folder = target.is_dir()
        found = (
            sorted(p for p in target.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf")
            if folder
            else [target]
        )
        known = {row["path"]: row["sha256"] for row in self.files()}
        report = IndexReport()
        # A file that moved must be forgotten first, or its new place would look like a copy.
        for path in known:
            gone = not Path(path).exists()
            if gone and folder and Path(path).is_relative_to(target):
                self.remove_file(path)
                report.removed += 1
                log(f"removed  {Path(path).name}")
        digests = {path: _sha256(path) for path in found}
        # Only files that still have this content count, or two files that swap would both be lost.
        indexed = {
            row["sha256"]: row["path"]
            for row in self.files()
            if digests.get(Path(row["path"]), row["sha256"]) == row["sha256"]
        }
        for path, digest in digests.items():
            if known.get(str(path)) == digest:
                report.unchanged += 1
                continue
            # Five places go to the model. Two copies of one file would waste two of them.
            if digest in indexed:
                # A copy would fill the few places in the answer with the same page twice.
                self.remove_file(str(path))
                report.copies += 1
                log(f"copy     {path.name}: same as {Path(indexed[digest]).name}")
                continue
            try:
                pages, ocr_pages, count, hidden = self.add_file(path, digest, progress)
            except Exception as error:
                if isinstance(error, ModelError):
                    raise
                # One broken PDF should not stop the rest of the folder.
                report.failed += 1
                log(f"skipped  {path.name}: {error}")
                continue
            report.added += 1
            indexed[digest] = str(path)
            scanned = f", {ocr_pages} read with OCR" if ocr_pages else ""
            log(f"indexed  {path.name}: {pages} pages{scanned}, {count} chunks")
            for number, text in hidden.items():
                short = text if len(text) <= 80 else f"{text[:80]}..."
                log(f"hidden   {path.name}, page {number}: left out invisible text: {short}")
        return report

    # Searching

    # Search 1, by meaning: "holiday" also finds "paid leave".
    def _vector_ids(self, question: str, path: str | None) -> list[str]:
        result = self.vectors.query(
            query_embeddings=[self.models.embed_query(question)],
            n_results=min(CANDIDATES, self.vectors.count()),
            where={"path": path} if path else None,
            include=[],
        )
        return result["ids"][0]

    # Search 2, by word: a code like "E24" has no meaning, so here the exact word counts.
    def _keyword_ids(self, question: str, path: str | None) -> list[str]:
        query = keyword_query(question)
        if not query:
            return []
        with self._db() as db:
            rows = db.execute(
                "SELECT id FROM chunks_fts WHERE chunks_fts MATCH :query "
                "AND (:path IS NULL OR id IN (SELECT id FROM chunks WHERE path = :path)) "
                "ORDER BY rank LIMIT :limit",
                {"query": query, "path": path, "limit": CANDIDATES},
            ).fetchall()
        return [row["id"] for row in rows]

    def search(
        self, question: str, k: int = TOP_K, mode: Mode = "hybrid", path: str | None = None
    ) -> list[Chunk]:
        """The best chunks for a question, from all files or only from the one at `path`."""
        self._check_model(claim=False)
        if self.vectors.count() == 0:
            raise IndexNotReady("Nothing is indexed yet. Run: askpdf index path/to/your/pdfs")
        # Both modes can run alone. I need that for the exam, to see whether two searches really
        # beat one.
        rankings = []
        if mode in ("hybrid", "vector"):
            rankings.append(self._vector_ids(question, path))
        if mode in ("hybrid", "keyword"):
            rankings.append(self._keyword_ids(question, path))
        ids = merge_rankings(rankings)[:k]
        with self._db() as db:
            marks = ",".join("?" * len(ids))
            rows = db.execute(f"SELECT * FROM chunks WHERE id IN ({marks})", ids).fetchall()
        by_id = {row["id"]: Chunk(**dict(row)) for row in rows}
        return [by_id[i] for i in ids if i in by_id]
