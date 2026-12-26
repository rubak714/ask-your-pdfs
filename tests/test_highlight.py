from conftest import SAMPLES

from askpdf.highlight import join_lines, locate, page_with_passage


def yellow_rows(image):
    """The heights at which the picture has marked pixels."""
    pixels = image.load()
    return {
        y
        for y in range(image.height)
        for x in range(0, image.width, 4)
        if pixels[x, y][0] > 230 and pixels[x, y][2] < 110
    }


def test_locate_ignores_spaces_case_and_ligatures():
    units = [("The con\ufb01g", (0, 0, 1, 1)), ("FILE is", (1, 0, 2, 1)), ("here", (2, 0, 3, 1))]
    assert locate(units, "config file") == [(0, 0, 1, 1), (1, 0, 2, 1)]
    assert locate(units, "somewhere else") == []
    assert locate(units, "") == []


def test_characters_become_one_bar_per_line():
    boxes = [(0, 0, 5, 10), (6, 2, 9, 10), (0, 20, 5, 30)]
    assert join_lines(boxes) == [(0, 0, 9, 10), (0, 20, 5, 30)]


def test_only_the_passage_is_marked():
    manual = SAMPLES / "dishwasher-manual.pdf"
    marked = yellow_rows(page_with_passage(manual, 4, "E24: water does not drain."))
    assert 10 < len(marked) < 60
    assert not yellow_rows(page_with_passage(manual, 4, "not on this page"))
    assert not yellow_rows(page_with_passage(manual, 4, ""))


def test_a_passage_on_a_scan_is_marked_too():
    scan = SAMPLES / "tenant-notice-scan.pdf"
    assert yellow_rows(page_with_passage(scan, 1, "rises from 85 euros to 97 euros"))
