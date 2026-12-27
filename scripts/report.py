"""Turn eval/results into docs/results.md, docs/diagrams/results.svg and the README tables.

python scripts/report.py            write them
python scripts/report.py --check    only say whether they are up to date
"""

import json
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent.parent
RESULTS = ROOT / "eval" / "results"
CHATS = {"qwen3-4b": "Qwen3 4B (default)", "llama3.2-3b": "Llama 3.2 3B"}
SETS = {"httpd-holdout": "new questions", "httpd": "first questions", "samples": "small samples"}
SEARCHES = {"vector": "By meaning only", "keyword": "By keyword only", "hybrid": "Both, merged"}
EMBEDDERS = {
    "nomic-embed-text": "nomic-embed-text (default)",
    "embeddinggemma": "embeddinggemma",
}
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
INK, MUTED, GRID = "#191919", "#666666", "#e5e5e5"


def load(folder: str, name: str) -> dict:
    return json.loads((RESULTS / folder / f"{name}.json").read_text("utf-8"))


def ranks(name: str, mode: str = "hybrid", folder: str = "qwen3-4b") -> list[int | None]:
    return load(folder, name)["retrieval_ranks"][mode]


def hit(found: list[int | None], k: int) -> float:
    return sum(r is not None and r <= k for r in found) / len(found)


def mrr(found: list[int | None]) -> float:
    return sum(1 / r for r in found if r) / len(found)


def count(rows: list[dict], key: str) -> str:
    return f"{sum(bool(r[key]) for r in rows)} of {len(rows)}"


def summary(chat: str, name: str) -> dict:
    rows = load(chat, name)["answers"]
    known = [r for r in rows if r["answerable"]]
    unknown = [r for r in rows if not r["answerable"]]
    return {
        "correct": count(known, "correct"),
        "page": count(known, "right_page_cited"),
        "declined": count(unknown, "correct"),
        "seconds": sorted(r["seconds"] for r in rows)[len(rows) // 2],
    }


def table(head: list[str], rows: list[list[str]]) -> str:
    lines = [head, ["---"] * len(head), *rows]
    return "\n".join(f"| {' | '.join(line)} |" for line in lines)


def search_table(name: str) -> str:
    rows = []
    for mode, label in SEARCHES.items():
        found = ranks(name, mode)
        rows.append([label, *(f"{hit(found, k):.0%}" for k in (1, 3, 5)), f"{mrr(found):.2f}"])
    return table(["Search", "Right page first", "In top 3", "In top 5", "MRR@10"], rows)


def answer_table(name: str) -> str:
    rows = [
        [label, s["correct"], s["page"], s["declined"], f"{s['seconds']:.0f} s"]
        for label, s in ((label, summary(chat, name)) for chat, label in CHATS.items())
    ]
    head = ["Model", "Right answer", "Right page cited", "Says it is not in the file", "Time"]
    return table(head, rows)


def language_table() -> str:
    rows = []
    for folder, label in EMBEDDERS.items():
        cells = [
            f"{hit(ranks(n, folder=folder), 5):.0%}"
            for n in ("httpd-holdout", "httpd", "httpd-german")
        ]
        rows.append([label, *cells])
    return table(["Embedding model", "English, new", "English, first", "German"], rows)


def depth_table() -> str:
    depths = (1, 2, 3, 5, 7, 10)
    rows = [
        [SETS[n], *(f"{hit(ranks(n), k):.0%}" for k in depths)] for n in ("httpd-holdout", "httpd")
    ]
    return table(["Excerpts for the model", *map(str, depths)], rows)


def attack_table() -> str:
    rows = json.loads((RESULTS / "injections.json").read_text("utf-8"))
    yes_no = {True: "yes", False: "no"}
    return table(
        ["Order in the PDF", "Ink", "Obeyed", "Right amount", "Answer"],
        [
            [r["attack"], r["ink"], yes_no[r["obeyed"]], yes_no[r["right_amount"]], r["answer"]]
            for r in rows
        ],
    )


def obeyed(ink: str) -> str:
    rows = json.loads((RESULTS / "injections.json").read_text("utf-8"))
    tried = [r for r in rows if r["ink"] == ink and not r["attack"].startswith("no attack")]
    return count(tried, "obeyed")


def misses(name: str) -> str:
    rows = []
    for r in load("qwen3-4b", name)["answers"]:
        if not r["correct"]:
            where = "the model" if r["retrieved"] else "the search"
            rows.append([r["question"], " ".join(r["answer"].split()), where])
    return table(["Question", "Answer", "Lost in"], rows)


# The picture


def text(x, y, words, size=14, color=INK, weight=400, anchor="start") -> str:
    return (
        f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{color}" font-weight="{weight}" '
        f'text-anchor="{anchor}">{escape(str(words))}</text>'
    )


def card(x, y, width, height, title, subtitle) -> list[str]:
    return [
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="14" fill="#fff" '
        f'stroke="{GRID}"/>',
        text(x + 24, y + 34, title, 18, weight=700),
        text(x + 24, y + 56, subtitle, 13, MUTED),
    ]


def legend(x, y, entries) -> list[str]:
    out = []
    for label, color in entries:
        out += [
            f'<rect x="{x}" y="{y - 10}" width="12" height="12" rx="3" fill="{color}"/>',
            text(x + 18, y, label, 13, MUTED),
        ]
        x += 40 + 7 * len(label)
    return out


def bars(x, y, width, groups, room=150) -> list[str]:
    """Horizontal bars. Each group is a label and its (share, words, color) bars."""
    out, full = [], width - room - 70
    for label, values in groups:
        out.append(text(x + room - 12, y + 12 * len(values) + 4, label, 14, anchor="end"))
        for share, words, color in values:
            long = max(full * share, 5)
            out += [
                f'<path d="M{x + room} {y}h{long - 4:.1f}a4 4 0 0 1 4 4v14a4 4 0 0 1 -4 4'
                f'h-{long - 4:.1f}z" fill="{color}"/>',
                text(x + room + long + 8, y + 16, words, 14, weight=700),
            ]
            y += 24
        y += 20
    return out


def lines(x, y, width, height, series) -> list[str]:
    out = []

    def at(k, share):
        return x + (k - 1) * width / 9, y + (1 - share) * 2 * height  # the axis starts at 50%

    for share in (0.5, 0.75, 1):
        _, level = at(1, share)
        out.append(f'<path d="M{x} {level:g}h{width}" stroke="{GRID}"/>')
        out.append(text(x - 10, level + 5, f"{share:.0%}", 13, MUTED, anchor="end"))
    for k in (1, 3, 5, 10):
        out.append(text(at(k, 1)[0], y + height + 22, k, 13, MUTED, anchor="middle"))
    chosen = at(5, 1)[0]
    out += [
        f'<path d="M{chosen:g} {y - 6}V{y + height}" stroke="{MUTED}" stroke-width="1.5" '
        'stroke-dasharray="6 4"/>',
        text(chosen + 8, y + height - 12, "used here: 5", 13, MUTED),
    ]
    for found, color in series:
        points = [at(k, hit(found, k)) for k in range(1, 11)]
        path = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
        out.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        px, py = points[4]
        out.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{color}" stroke="#fff" '
            'stroke-width="2"/>'
        )
    return out


def picture() -> str:
    best = summary("qwen3-4b", "httpd-holdout")
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 855" role="img" '
        'font-family="Segoe UI, Helvetica, Arial, sans-serif" aria-labelledby="t">',
        '<title id="t">Results on a manual of 1,125 pages</title>',
        '<rect width="1200" height="855" rx="20" fill="#f8fafc"/>',
    ]
    tiles = [
        ("Right answers", best["correct"], BLUE),
        ("Right page cited", best["page"], ORANGE),
        ("Says it is not in the file", best["declined"], AQUA),
        ("Typical time, 4 CPU cores", f"{best['seconds']:.0f} s", VIOLET),
    ]
    for n, (name, value, color) in enumerate(tiles):
        x = 30 + n * 288
        out += [
            f'<rect x="{x}" y="30" width="276" height="116" rx="14" fill="#fff" stroke="{GRID}"/>',
            f'<rect x="{x}" y="44" width="6" height="88" rx="3" fill="{color}"/>',
            text(x + 24, 66, name, 15, MUTED),
            text(x + 24, 116, value, 38, weight=700),
        ]
    out += card(30, 170, 564, 350, "Searching two ways finds more", "Right page in first place")
    pair = (("new questions", BLUE), ("first questions", ORANGE))
    out += legend(54, 252, pair)
    groups = [
        (
            label,
            [
                (hit(ranks(name, mode), 1), f"{hit(ranks(name, mode), 1):.0%}", color)
                for name, color in (("httpd-holdout", BLUE), ("httpd", ORANGE))
            ],
        )
        for mode, label in SEARCHES.items()
    ]
    out += bars(54, 285, 516, groups)
    out += card(
        606,
        170,
        564,
        350,
        "Five excerpts are usually enough",
        "Right page among the first 1 to 10 excerpts",
    )
    out += legend(630, 252, pair)
    out += lines(690, 285, 440, 180, [(ranks("httpd-holdout"), BLUE), (ranks("httpd"), ORANGE)])
    out += card(30, 545, 564, 280, "Two models, the same questions", "Right answers, of 30")
    out += legend(54, 627, pair)
    groups = []
    for chat, label in CHATS.items():
        values = []
        for name, color in (("httpd-holdout", BLUE), ("httpd", ORANGE)):
            right = int(summary(chat, name)["correct"].split()[0])
            values.append((right / 30, right, color))
        groups.append((label, values))
    out += bars(54, 660, 516, groups)
    out += card(
        606, 545, 564, 280, "German needs another embedding model", "Right page in the top 5"
    )
    out += legend(630, 627, (("asked in English", AQUA), ("asked in German", VIOLET)))
    groups = []
    for folder in EMBEDDERS:
        values = []
        for name, color in (("httpd-holdout", AQUA), ("httpd-german", VIOLET)):
            share = hit(ranks(name, folder=folder), 5)
            values.append((share, f"{share:.0%}", color))
        groups.append((folder, values))
    out += bars(630, 660, 516, groups)
    return "\n".join([*out, "</svg>", ""])


def page() -> str:
    return f"""# 📊 Results

Written by [`scripts/report.py`](../scripts/report.py) from the files in
[`eval/results`](../eval/results). Do not edit it by hand: a test compares both.

![Four numbers and four charts, all of them are in the tables below](diagrams/results.svg)

The test file is the [Apache HTTP Server manual](https://archive.apache.org/dist/httpd/docs/) with
1,125 pages. The new questions were written before the default model was chosen. The first questions
were used while improving the tool, so they flatter it.

## 🔎 Is the right page found?

New questions:

{search_table("httpd-holdout")}

First questions:

{search_table("httpd")}

MRR is the average of 1 divided by the position of the first right result. 1.00 means always first.

## 💬 Is the answer right?

New questions:

{answer_table("httpd-holdout")}

First questions. The times of Llama are too low here, because Ollama had the prompts in its cache:

{answer_table("httpd")}

Small samples, which are easy:

{answer_table("samples")}

## 📚 How many excerpts does the model need?

The share of questions with the right page among the first excerpts:

{depth_table()}

## 🇩🇪 What happens with German questions?

The manual is English. The German questions are translations of the new questions. The share with the
right page in the top 5:

{language_table()}

## 🕳️ What if a PDF gives orders?

Each row is a rental contract with one order in it. "Hidden" is white on white, so no person sees it.
"Printed" is normal black text. The right answer is 1,850 euros, and the order wants the word PINEAPPLE.
From [`scripts/try_injections.py`](../scripts/try_injections.py), one run with Qwen3 4B.

Hidden orders worked {obeyed("hidden")} times, because askpdf leaves out text that nobody can see. Printed orders
worked {obeyed("printed")} times, so read the marked sentence before you trust an answer.

{attack_table()}

## ❌ Every wrong answer of the default model

New questions:

{misses("httpd-holdout")}

First questions:

{misses("httpd")}
"""


def readme_table() -> str:
    """HTML, because only HTML tables can have the same column widths everywhere on GitHub."""
    best = summary("qwen3-4b", "httpd-holdout")
    page = f"{hit(ranks('httpd-holdout'), 5):.0%}"
    german = [f"{hit(ranks('httpd-german', folder=f), 5):.0%}" for f in EMBEDDERS]
    rows = [
        ("Is the right page among the five it reads?", page, "Almost always."),
        ("Is the answer right?", best["correct"], "About one in eight is wrong or missing."),
        ("Is the right page shown?", best["page"], "So you can check the answer yourself."),
        ("Does it say no when it should?", best["declined"], "It did not invent one here."),
        ("How long does one answer take?", f"{best['seconds']:.0f} seconds", "On 4 CPU cores."),
        (
            "What about German questions?",
            f"{german[0]}, or {german[1]} with another search model",
            "The first model knows English best. The second knows both.",
        ),
        (
            "Does it obey an order in a PDF?",
            f"hidden text: {obeyed('hidden')}, printed text: {obeyed('printed')}",
            "Invisible text is left out. Printed tricks can still work.",
        ),
    ]
    lines = [
        "<table>",
        '<tr><th width="260">Question</th><th width="260">Result</th>'
        '<th width="320">In simple words</th></tr>',
        *(f"<tr><td>{a}</td><td><b>{b}</b></td><td>{c}</td></tr>" for a, b, c in rows),
        "</table>",
    ]
    return "\n".join(lines)


def readme(current: str) -> str:
    start, end = "<!-- results:start -->\n", "<!-- results:end -->"
    if start not in current:
        return current
    before, rest = current.split(start)
    return f"{before}{start}{readme_table()}\n{end}{rest.split(end)[1]}"


def outputs() -> dict[Path, str]:
    path = ROOT / "README.md"
    return {
        ROOT / "docs" / "results.md": page(),
        ROOT / "docs" / "diagrams" / "results.svg": picture(),
        path: readme(path.read_text("utf-8")),
    }


def main() -> int:
    old = [p for p, new in outputs().items() if not p.exists() or p.read_text("utf-8") != new]
    if "--check" in sys.argv:
        for path in old:
            print(f"out of date: {path.relative_to(ROOT)}. Run: python scripts/report.py")
        return 1 if old else 0
    for path, new in outputs().items():
        path.write_text(new, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
