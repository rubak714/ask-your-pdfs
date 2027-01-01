"""Compare two exams of the same questions, and name every answer that got worse.

    python scripts/compare_runs.py eval/results/qwen3-4b/httpd-holdout.json my-new-run.json

It ends with an error if the new run lost a right answer, so it can stop a bad change.
"""

import argparse
import json
from pathlib import Path


# An average can hide a loss: one answer gets better, another one gets worse, and the number stays.
# So I compare question by question.
def compare(old: list[dict], new: list[dict]) -> tuple[list[dict], list[dict]]:
    """The answers that are wrong now and were right before, and the other way round."""
    before = {row["question"]: row for row in old}
    # Two exams with different questions cannot be compared, so I stop instead of guessing.
    if set(before) != {row["question"] for row in new}:
        raise ValueError("The two runs do not have the same questions.")
    worse = [r for r in new if before[r["question"]]["correct"] and not r["correct"]]
    better = [r for r in new if r["correct"] and not before[r["question"]]["correct"]]
    return worse, better


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    args = parser.parse_args()
    old, new = (json.loads(p.read_text("utf-8"))["answers"] for p in (args.old, args.new))
    worse, better = compare(old, new)
    for title, rows in (("WORSE", worse), ("better", better)):
        for row in rows:
            print(f"{title:6}  {row['question']}\n        {row['answer']}")
    right = [sum(r["correct"] for r in rows) for rows in (old, new)]
    print(f"\nRight answers: {right[0]} before, {right[1]} now, of {len(new)}")
    print(f"{len(worse)} got worse, {len(better)} got better")
    # Exit code 1 means "stop" for GitHub Actions and for every other program that runs this.
    return 1 if worse else 0


if __name__ == "__main__":
    raise SystemExit(main())
