"""The commands as a person types them, with a fake in place of Ollama."""

import sys

import pytest

from askpdf import cli
from askpdf.models import ModelError


@pytest.fixture
def run(monkeypatch, capsys, tmp_path, models):
    monkeypatch.setenv("ASKPDF_INDEX_DIR", str(tmp_path / "index"))
    monkeypatch.setattr(cli, "OllamaModels", lambda settings: models)

    def run(*words):
        monkeypatch.setattr(sys, "argv", ["askpdf", *map(str, words)])
        code = cli.main()
        out, err = capsys.readouterr()
        return code, out, err

    return run


def test_index_then_ask_names_the_page(run, folder, models):
    code, out, _ = run("index", folder)
    assert code == 0 and "2 indexed" in out
    models.reply = "Add salt when the light is on. [1]"
    code, out, _ = run("ask", "when do I add salt to the dishwasher?")
    assert code == 0
    assert "[1] dishwasher-manual.pdf, page" in out


def test_an_answer_without_a_source_gets_a_warning(run, folder, models):
    run("index", folder)
    models.reply = "Forty."
    assert "check this answer yourself" in run("ask", "how many hours?")[1]


def test_asking_before_indexing_says_what_to_do(run):
    code, _, err = run("ask", "anything")
    assert code == 1 and "askpdf index" in err


def test_a_wrong_path_is_one_line_and_not_a_traceback(run, tmp_path):
    code, _, err = run("index", tmp_path / "missing")
    assert code == 1 and err.startswith("askpdf: No such file") and err.count("\n") == 1


def test_files_lists_what_is_indexed(run, folder):
    assert "Nothing is indexed" in run("files")[1]
    run("index", folder)
    out = run("files")[1]
    assert "employee-handbook.pdf" in out and "dishwasher-manual.pdf" in out


def test_check_names_the_missing_model_and_the_command_that_gets_it(run, models, folder):
    models.available = ["nomic-embed-text:latest"]
    code, out, _ = run("check")
    assert code == 1
    assert "ok       nomic-embed-text" in out
    assert "ollama pull qwen3" in out


def test_check_passes_when_everything_is_there(run, models, folder):
    models.available = ["nomic-embed-text:latest", "qwen3:4b-instruct-2507-q4_K_M"]
    run("index", folder)
    code, out, _ = run("check")
    assert code == 0 and "2 files" in out


def test_check_explains_that_ollama_is_not_running(run, models):
    def installed():
        raise ModelError("Cannot reach Ollama. Start the app, or run: ollama serve")

    models.installed = installed
    code, _, err = run("check")
    assert code == 1 and "ollama serve" in err
