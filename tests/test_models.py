import pytest

from askpdf.config import Settings
from askpdf.models import ModelError, OllamaModels


def test_an_ollama_server_on_another_computer_is_refused(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "http://gpu-server.example:11434")
    with pytest.raises(ModelError, match="another computer"):
        OllamaModels(Settings())


@pytest.mark.parametrize("host", ["", "127.0.0.1:11434", "http://localhost:1234", "0.0.0.0"])
def test_ollama_on_this_computer_is_accepted(monkeypatch, host):
    monkeypatch.setenv("OLLAMA_HOST", host)
    OllamaModels(Settings())


@pytest.mark.parametrize("name", ["gpt-oss:120b-cloud", "kimi-k2.5:cloud"])
def test_a_model_in_the_ollama_cloud_is_refused(name):
    with pytest.raises(ModelError, match="cloud"):
        OllamaModels(Settings(chat_model=name))


def test_the_nomic_model_gets_the_prefixes_it_was_trained_with():
    models = OllamaModels(Settings(embed_model="nomic-embed-text"))
    assert (models.document_prefix, models.query_prefix) == ("search_document: ", "search_query: ")
    assert OllamaModels(Settings(embed_model="bge-m3")).query_prefix == ""


def test_embeddinggemma_gets_its_own_prefixes():
    models = OllamaModels(Settings(embed_model="embeddinggemma"))
    assert models.query_prefix == "task: search result | query: "
    assert models.document_prefix == "title: none | text: "
