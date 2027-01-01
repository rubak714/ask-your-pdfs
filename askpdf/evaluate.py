"""Measure how often the right page is retrieved, and optionally how often the answer is right.

A question file is JSON Lines. Answerable questions name the file and every page that holds
the answer; `expect` lists strings the answer must contain (a nested list means "any of these"):

    {"question": "...", "file": "manual.pdf", "pages": [12], "expect": ["7 bar"]}
    {"question": "...", "answerable": false}
"""

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from .answer import ask
from .index import Chunk, Index, Mode
from .models import OllamaModels

# I test each search alone and both together. Only then can I say that two are better than one.
MODES: tuple[Mode, ...] = ("vector", "keyword", "hybrid")


# One exam question, with the page that holds the answer. Some questions have no answer on
# purpose.
@dataclass(frozen=True)
class Question:
    question: str
    file: str = ""
    pages: tuple[int, ...] = ()
    expect: tuple = ()
    answerable: bool = True

    def matches(self, chunk: Chunk) -> bool:
        return chunk.name == self.file and chunk.page in self.pages


# I measure the search on its own. If the right page was never found, the model cannot be blamed.
@dataclass
class RetrievalScore:
    ranks: list[int | None] = field(default_factory=list)  # rank of the first right chunk

    def hit_at(self, k: int) -> float:
        return sum(r is not None and r <= k for r in self.ranks) / len(self.ranks)

    # MRR rewards a right page near the top: place 1 gives 1, place 2 gives 1/2, place 4 gives
    # 1/4.
    @property
    def mrr(self) -> float:
        return sum(1 / r for r in self.ranks if r) / len(self.ranks)


def load_questions(path: Path) -> list[Question]:
    questions = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            for key in ("pages", "expect"):
                row[key] = tuple(row.get(key, ()))
            question = Question(**row)
        except (json.JSONDecodeError, TypeError) as error:
            raise ValueError(f"{path}, line {number}: {error}") from error
        if question.answerable and not (question.file and question.pages):
            raise ValueError(f"{path}, line {number}: needs 'file' and 'pages'")
        questions.append(question)
    if not any(q.answerable for q in questions):
        raise ValueError(f"{path} has no answerable questions")
    return questions


def score_retrieval(index: Index, questions: list[Question], mode: Mode, depth: int = 10):
    score = RetrievalScore()
    for q in questions:
        if q.answerable:
            found = index.search(q.question, k=depth, mode=mode)
            score.ranks.append(next((i for i, c in enumerate(found, 1) if q.matches(c)), None))
    return score


# I check the answer with plain rules, not with a second AI. Then nobody has to trust a judge that
# also makes mistakes.
def contains_expected(text: str, expect: tuple) -> bool:
    def normal(s: str) -> str:
        return " ".join(s.lower().replace(",", "").split())

    def found(option: str) -> bool:
        # "1" must not match "10", nor "one" match "none". Longer words may take an ending.
        end = r"(?!\w)" if len(option) <= 3 else ""
        return re.search(rf"(?<!\w){re.escape(normal(option))}{end}", text) is not None

    text = normal(text)
    groups = [[e] if isinstance(e, str) else e for e in expect]
    return all(any(found(option) for option in group) for group in groups)


# Every answer is stored, also the wrong ones. A percentage alone would not show me what went
# wrong.
def score_answers(
    index: Index, models: OllamaModels, questions: list[Question], log=print
) -> list[dict]:
    rows = []
    for number, q in enumerate(questions, start=1):
        started = time.perf_counter()
        result = ask(index, models, q.question)
        seconds = time.perf_counter() - started
        row = {
            "question": q.question,
            "answerable": q.answerable,
            "answer": result.text,
            "found": result.found,
            "cited": [[c.name, c.page] for c in result.cited],
            "seconds": round(seconds, 1),
        }
        if q.answerable:
            row["retrieved"] = any(q.matches(c) for c in result.retrieved)
            row["correct"] = result.found and contains_expected(result.text, q.expect)
            row["right_page_cited"] = any(q.matches(c) for c in result.cited)
        else:
            row["correct"] = not result.found
        rows.append(row)
        log(f"{number}/{len(questions)} {'ok ' if row['correct'] else 'BAD'} {q.question}")
    return rows


def share(rows: list[dict], key: str) -> str:
    good = sum(bool(r[key]) for r in rows)
    return f"{good}/{len(rows)} ({good / len(rows):.0%})" if rows else "n/a"


def retrieval_table(scores: dict[str, RetrievalScore]) -> str:
    lines = [
        "| Search | Right page first | In top 3 | In top 5 | MRR@10 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for mode, s in scores.items():
        cells = " | ".join(f"{s.hit_at(k):.0%}" for k in (1, 3, 5))
        lines.append(f"| {mode} | {cells} | {s.mrr:.2f} |")
    return "\n".join(lines)


def answer_table(rows: list[dict]) -> str:
    yes = [r for r in rows if r["answerable"]]
    no = [r for r in rows if not r["answerable"]]
    times = sorted(r["seconds"] for r in rows)
    return "\n".join(
        [
            "| Measure | Result |",
            "| --- | --- |",
            f"| Answer contains the expected fact | {share(yes, 'correct')} |",
            f"| Answer cites a right page | {share(yes, 'right_page_cited')} |",
            f"| Declines when the files hold no answer | {share(no, 'correct')} |",
            f"| Median time per answer | {times[len(times) // 2]:.0f} s |",
        ]
    )
