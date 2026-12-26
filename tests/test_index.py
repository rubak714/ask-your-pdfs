import pytest
from conftest import write_pdf

from askpdf.config import Settings
from askpdf.index import Index, IndexNotReady
from askpdf.models import ModelError


def test_every_mode_finds_the_right_page(index, folder):
    index.sync(folder)
    for mode in ("hybrid", "vector", "keyword"):
        top = index.search("error code E24 water does not drain", mode=mode)[0]
        assert (top.name, top.page) == ("dishwasher-manual.pdf", 4)


def test_unchanged_files_are_not_embedded_again(index, models, folder):
    assert index.sync(folder).added == 2
    before = models.embedded
    report = index.sync(folder)
    assert (report.added, report.unchanged) == (0, 2)
    assert models.embedded == before


def test_changed_and_deleted_files_leave_nothing_behind(index, folder):
    index.sync(folder)
    manual, handbook = folder / "dishwasher-manual.pdf", folder / "employee-handbook.pdf"
    manual.write_bytes(handbook.read_bytes())
    handbook.unlink()
    report = index.sync(folder)
    assert (report.added, report.removed) == (1, 1)
    assert index.vectors.count() == index.files()[0]["chunks"] == 6
    assert "E24" not in " ".join(c.text for c in index.search("E24 drain", k=20))


def test_one_broken_file_does_not_stop_the_rest(index, folder):
    (folder / "broken.pdf").write_bytes(b"not a pdf")
    lines = []
    report = index.sync(folder, log=lines.append)
    assert (report.added, report.failed) == (2, 1)
    assert any("broken.pdf" in line for line in lines)


def test_ollama_failure_stops_the_run_and_can_be_resumed(index, models, folder, monkeypatch):
    def fail(texts):
        raise ModelError("down")

    with monkeypatch.context() as patch:
        patch.setattr(models, "embed_documents", fail)
        with pytest.raises(ModelError):
            index.sync(folder)
    assert index.sync(folder).added == 2


def test_searching_an_empty_index_explains_what_to_do(index):
    with pytest.raises(IndexNotReady, match="askpdf index"):
        index.search("anything")


def test_changing_the_embedding_model_is_refused(index, models, folder, settings):
    index.sync(folder)
    other = Index(Settings(index_dir=settings.index_dir, embed_model="other"), models)
    with pytest.raises(IndexNotReady, match="built with 'fake'"):
        other.search("leave")


def test_punctuation_only_question_does_not_crash(index, folder):
    index.sync(folder)
    assert index.search("???")


def test_blank_pages_are_counted(index, tmp_path):
    pages = ["The first page is about apples and pears.", "", "The last page is about oil engines."]
    index.sync(write_pdf(tmp_path / "a.pdf", pages))
    assert index.files()[0]["pages"] == 3
    assert index.search("oil engines")[0].page == 3


def test_an_interrupted_run_leaves_no_half_file(index, models, folder, monkeypatch):
    monkeypatch.setattr("askpdf.index.BATCH", 2)
    real, calls = models.embed_documents, []

    def interrupted(texts):
        calls.append(texts)
        if len(calls) > 2:
            raise KeyboardInterrupt
        return real(texts)

    monkeypatch.setattr(models, "embed_documents", interrupted)
    with pytest.raises(KeyboardInterrupt):
        index.sync(folder / "employee-handbook.pdf")
    assert index.vectors.count() == 0


def test_a_failed_update_keeps_the_old_version(index, models, folder, monkeypatch):
    index.sync(folder)
    manual = folder / "dishwasher-manual.pdf"
    write_pdf(manual, ["A completely new version of the manual."])

    def fail(texts):
        raise ModelError("down")

    monkeypatch.setattr(models, "embed_documents", fail)
    with pytest.raises(ModelError):
        index.sync(folder)
    assert index.search("E24 water does not drain")[0].name == "dishwasher-manual.pdf"


def test_a_copy_of_a_file_is_not_indexed_twice(index, folder):
    manual, copy = folder / "dishwasher-manual.pdf", folder / "manual (1).pdf"
    copy.write_bytes(manual.read_bytes())
    report = index.sync(folder)
    assert (report.added, report.copies) == (2, 1)
    manual.unlink()
    assert index.sync(folder).added == 1  # now the copy is the only one left
    assert index.search("E24 water does not drain")[0].name == "manual (1).pdf"


def test_two_files_that_swap_names_are_both_found(index, folder):
    index.sync(folder)
    a, b = folder / "dishwasher-manual.pdf", folder / "employee-handbook.pdf"
    manual, handbook = a.read_bytes(), b.read_bytes()
    a.write_bytes(handbook)
    b.write_bytes(manual)
    assert index.sync(folder).copies == 0
    assert index.search("E24 water does not drain")[0].name == "employee-handbook.pdf"
    assert index.search("annual leave days")[0].name == "dishwasher-manual.pdf"


def test_progress_reaches_the_end(index, folder):
    seen = []
    index.sync(folder, progress=lambda name, done, total: seen.append((name, done, total)))
    assert seen == [("dishwasher-manual.pdf", 5, 5), ("employee-handbook.pdf", 6, 6)]


def test_search_can_stay_inside_one_file(index, folder):
    index.sync(folder)
    path = index.find_file("handbook")
    for mode in ("hybrid", "vector", "keyword"):
        found = index.search("water filter and days of leave", mode=mode, path=path)
        assert found and {c.name for c in found} == {"employee-handbook.pdf"}


def test_an_unclear_file_name_lists_the_choices(index, folder):
    index.sync(folder)
    for name in ("pdf", "tax"):
        with pytest.raises(ValueError, match="dishwasher-manual.pdf, employee-handbook.pdf"):
            index.find_file(name)


def test_the_printed_page_number_is_shown_when_it_differs(index, tmp_path):
    from pypdf import PdfWriter
    from pypdf.constants import PageLabelStyle

    source = write_pdf(
        tmp_path / "a.pdf",
        ["A foreword about the history of bridges.", "The first chapter is about steel cables."],
    )
    writer = PdfWriter(clone_from=source)
    writer.set_page_label(0, 0, style=PageLabelStyle.LOWERCASE_ROMAN)
    writer.set_page_label(1, 1, style=PageLabelStyle.DECIMAL)
    writer.write(source)
    index.sync(source)
    assert index.search("steel cables")[0].place == "page 2 (printed as 1)"


def test_an_older_index_still_opens(index, models, settings, folder):
    index.sync(folder)
    with index._db() as db:
        db.execute("ALTER TABLE chunks DROP COLUMN label")
    assert Index(settings, models).search("E24 drain")[0].place == "page 4"
