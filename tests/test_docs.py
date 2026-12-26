"""The numbers in the documents must be the measured ones."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_the_results_page_the_picture_and_the_readme_are_up_to_date():
    spec = importlib.util.spec_from_file_location("report", ROOT / "scripts" / "report.py")
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    old = [p.name for p, new in report.outputs().items() if p.read_text("utf-8") != new]
    assert not old, "run: python scripts/report.py"
