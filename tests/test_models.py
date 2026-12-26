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
