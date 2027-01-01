"""The two things we ask Ollama for: embeddings and chat."""

from collections.abc import Iterator

import ollama

from .config import Settings

# The promise of this project is "no file leaves the computer". This list is how I check it.
THIS_COMPUTER = {"127.0.0.1", "localhost", "::1", "0.0.0.0"}
NUM_CTX = 4096  # room for five chunks, the instructions and the answer


# I use my own error type, so the page can show one clear sentence instead of a long Python error.
class ModelError(RuntimeError):
    """Ollama is not reachable, or a model has not been pulled."""


# Everything that talks to a model goes through this class. So the tests can swap it for a fake,
# and I have to check the privacy rule in one place only.
class OllamaModels:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = ollama.Client()  # honours OLLAMA_HOST
        host = self.client._client.base_url.host
        if host not in THIS_COMPUTER:
            raise ModelError(f"OLLAMA_HOST is '{host}'. Your files would go to another computer.")
        for model in (settings.chat_model, settings.embed_model):
            if model.endswith("cloud"):  # Ollama runs these on its own servers
                raise ModelError(
                    f"'{model}' runs in the cloud. Your files would leave this computer."
                )
        # Both of these are trained with a task prefix and retrieve worse without it.
        self.document_prefix = self.query_prefix = ""
        if "nomic-embed" in settings.embed_model:
            self.document_prefix, self.query_prefix = "search_document: ", "search_query: "
        elif "embeddinggemma" in settings.embed_model:
            self.document_prefix = "title: none | text: "
            self.query_prefix = "task: search result | query: "

    # A beginner should read what to type next, not "404". That is the only job of this function.
    def _explain(self, error: Exception, model: str) -> ModelError:
        if isinstance(error, ollama.ResponseError) and error.status_code == 404:
            return ModelError(f"Model '{model}' is missing. Run: ollama pull {model}")
        if isinstance(error, ConnectionError):
            return ModelError("Cannot reach Ollama. Start the app, or run: ollama serve")
        return ModelError(f"Ollama failed: {error}")

    def installed(self) -> list[str]:
        try:
            return [m.model for m in self.client.list().models]
        except (ollama.ResponseError, ConnectionError) as error:
            raise self._explain(error, "") from error

    # An embedding is a long list of numbers that stands for the meaning of a text. Texts with a
    # similar meaning get similar numbers, so I can search by meaning.
    def _embed(self, texts: list[str]) -> list[list[float]]:
        model = self.settings.embed_model
        try:
            return [list(v) for v in self.client.embed(model=model, input=texts).embeddings]
        except (ollama.ResponseError, ConnectionError) as error:
            raise self._explain(error, model) from error

    # Pages and questions get different prefixes, because the model was trained that way. That is
    # why there are two functions.
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed([self.document_prefix + t for t in texts])

    def embed_query(self, text: str) -> list[float]:
        return self._embed([self.query_prefix + text])[0]

    def chat(self, system: str, user: str) -> Iterator[str]:
        """The reply, piece by piece, as the model writes it."""
        model = self.settings.chat_model
        try:
            for part in self.client.chat(
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                # Temperature 0 means: take the most likely word, do not play. With a fixed seed,
                # the same question gives the same answer, and I can measure it.
                options={"temperature": 0, "seed": 1, "num_ctx": NUM_CTX},
                stream=True,
            ):
                yield part.message.content or ""
        except (ollama.ResponseError, ConnectionError) as error:
            raise self._explain(error, model) from error
