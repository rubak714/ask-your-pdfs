import json

import pytest
from fastapi.testclient import TestClient

from askpdf.answer import ask, ask_in_steps, parse_reply, passage
from askpdf.evaluate import RetrievalScore, contains_expected, load_questions, score_retrieval
from askpdf.index import Chunk
from askpdf.models import ModelError
from askpdf.web import create_app

CHUNKS = [Chunk(str(n), "/a.pdf", "a.pdf", n, f"text {n}") for n in (1, 2, 3)]


def test_citations_map_to_pages_in_order_of_mention():
    answer = parse_reply("First [3]. Second [1, 3].", CHUNKS)
    assert [c.page for c in answer.cited] == [3, 1]


def test_invented_citations_are_removed():
    answer = parse_reply("A fact [9]. Another [2, 7].", CHUNKS)
    assert "9" not in answer.text and "7" not in answer.text
    assert [c.page for c in answer.cited] == [2]


def test_a_citation_moves_to_the_excerpt_that_holds_the_fact():
    chunks = [
        Chunk("a", "/a.pdf", "a.pdf", 4, "E24: water does not drain. Clean the filter."),
        Chunk("b", "/b.pdf", "b.pdf", 1, "The lift will be out of service in April."),
    ]
    answer = parse_reply("Error E24 means the water does not drain. [2]", chunks)
    assert [c.page for c in answer.cited] == [4]
    assert answer.text.endswith("[1]")
    right = parse_reply("The lift is out of service in April. [2]", chunks)
    assert [c.page for c in right.cited] == [1]


def test_not_found_has_no_sources():
    answer = parse_reply("NOT_FOUND", CHUNKS)
    assert not answer.found and answer.cited == []


def test_ask_sends_numbered_excerpts_with_their_pages(index, models, folder):
    index.sync(folder)
    answer = ask(index, models, "What does E24 mean?")
    assert "[1] (dishwasher-manual.pdf, page 4)" in models.prompts[0]
    assert answer.cited[0].page == 4


def test_expected_answers():
    assert contains_expected("It is 1,000,000 bytes", ("1000000",))
    assert contains_expected("Ten years", (["10 years", "ten years"],))
    assert not contains_expected("Five", ("ten",))
    assert not contains_expected("Up to 10", ("1",))
    assert contains_expected("It forks a child. Use -t.", ("fork", "-t"))


def test_retrieval_score():
    score = RetrievalScore([1, 4, None, 2])
    assert score.hit_at(1) == 0.25
    assert score.hit_at(5) == 0.75
    assert score.mrr == pytest.approx((1 + 0.25 + 0.5) / 4)


def test_scoring_reads_a_question_file(index, folder, tmp_path):
    index.sync(folder)
    rows = [
        {"question": "error E24 drain", "file": "dishwasher-manual.pdf", "pages": [4]},
        {"question": "Unknown?", "answerable": False},
    ]
    path = tmp_path / "q.jsonl"
    path.write_text("\n".join(map(json.dumps, rows)))
    assert score_retrieval(index, load_questions(path), "hybrid").ranks == [1]
    path.write_text('{"question": "no page given"}')
    with pytest.raises(ValueError, match="line 1"):
        load_questions(path)


@pytest.fixture
def client(index, models, folder):
    index.sync(folder)
    return TestClient(create_app(index, models), base_url="http://127.0.0.1")


def stream(client, **body):
    return [json.loads(line) for line in client.post("/api/ask", json=body).text.splitlines()]


def test_web_hides_the_code_word_for_no_answer(client, models):
    models.reply = "NOT_FOUND"
    steps = stream(client, question="Who won the cup?")
    assert [list(s) for s in steps] == [["sources"], ["result"]]
    assert steps[-1]["result"]["found"] is False


def test_web_reports_an_error_that_happens_while_writing(client, models, monkeypatch):
    def broken(system, user):
        yield "The "
        raise ModelError("Ollama stopped")

    monkeypatch.setattr(models, "chat", broken)
    assert stream(client, question="What does E24 mean?")[-1] == {"error": "Ollama stopped"}


def test_web_can_ask_one_file(client):
    names = [f["name"] for f in client.get("/api/files").json()]
    steps = stream(client, question="days of leave", file=names.index("dishwasher-manual.pdf"))
    assert {s["name"] for s in steps[0]["sources"]} == {"dishwasher-manual.pdf"}


def test_web_answer_and_page_image(client):
    assert "Ask your PDFs" in client.get("/").text
    steps = stream(client, question="What does E24 mean?")
    source = steps[0]["sources"][0]
    assert source["page"] == 4
    assert "path" not in source
    assert steps[1] == {"draft": "T"}
    assert steps[-1]["result"]["text"] == "The answer. [1]"
    passage = steps[-1]["result"]["passages"]["1"]
    url = f"/api/files/{source['file']}/pages/{source['page']}"
    image = client.get(url, params={"passage": passage})
    assert image.content.startswith(b"\x89PNG")


def test_web_rejects_bad_input(client):
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
    assert client.get("/api/files/0/pages/999").status_code == 404
    assert client.get("/api/files/99/pages/1").status_code == 404
    assert client.post("/api/ask", json={"question": "Hi", "file": 99}).status_code == 404
    assert client.get("/api/files", headers={"host": "evil.example"}).status_code == 400


def test_the_passage_is_the_sentence_that_supports_the_answer(index, folder):
    index.sync(folder)
    chunk = index.search("E24 water does not drain")[0]
    text = passage("E24 means that the water does not drain.", chunk)
    assert text.startswith("E24: water does not drain")
    assert "E18" not in text


def test_steps_come_in_order(index, models, folder):
    index.sync(folder)
    first, *middle, last = ask_in_steps(index, models, "What does E24 mean?")
    assert first[0].page == 4
    assert "".join(middle) == models.reply
    assert last.cited == [first[0]]


def test_the_number_of_a_source_does_not_choose_the_sentence():
    text = (
        "Handbook, page 2 Full-time staff get 29 days of paid leave per calendar year. "
        "Unused days move into the next year. They expire on 31 March."
    )
    chunk = Chunk("", "", "handbook.pdf", 2, text)
    answer = "Leave days left over from last year expire on 31 March [2]."
    assert passage(answer, chunk) == "They expire on 31 March."
