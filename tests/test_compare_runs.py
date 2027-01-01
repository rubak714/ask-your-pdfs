import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_demo import build  # noqa: E402
from compare_runs import compare  # noqa: E402


def run(**answers):
    return [{"question": q, "correct": right, "answer": ""} for q, right in answers.items()]


def test_a_lost_answer_is_found_although_the_average_is_the_same():
    worse, better = compare(run(a=True, b=False), run(a=False, b=True))
    assert [r["question"] for r in worse] == ["a"]
    assert [r["question"] for r in better] == ["b"]


def test_exams_with_different_questions_are_refused():
    with pytest.raises(ValueError):
        compare(run(a=True), run(b=True))


def test_the_demo_shows_every_recorded_answer(tmp_path):
    build(tmp_path)
    page = (tmp_path / "index.html").read_text("utf-8")
    recorded = json.loads((ROOT / "eval/results/qwen3-4b/samples.json").read_text("utf-8"))
    assert all(json.dumps(a["question"]) in page for a in recorded["answers"])
    assert len(list(tmp_path.glob("page-*.webp"))) == sum(a["found"] for a in recorded["answers"])
