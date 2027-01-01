"""A small local web page: ask, read the answer, and look at the page it came from."""

import io
import json
from collections.abc import Iterator
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .answer import NOT_FOUND, Answer, ask_in_steps, passage
from .highlight import page_with_passage
from .index import Index, IndexNotReady
from .models import ModelError, OllamaModels


# I limit the length, so one huge question cannot block the model.
class AskBody(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    file: int | None = None  # its place in the list of files, or None for all files


# The app gets its index and models from outside. In a test I can hand in small fake ones.
def create_app(index: Index, models: OllamaModels) -> FastAPI:
    app = FastAPI(title="Ask your PDFs", docs_url=None, redoc_url=None, openapi_url=None)
    # Refusing other host names stops a web page elsewhere from reaching this
    # server by pointing its own domain at 127.0.0.1.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.exception_handler(ModelError)
    @app.exception_handler(IndexNotReady)
    def not_ready(request: Request, error: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=503)

    @app.get("/")
    def home() -> FileResponse:
        return FileResponse(Path(__file__).with_name("page.html"))

    @app.get("/api/files")
    def files() -> list[dict]:
        keys = ("name", "pages", "ocr_pages", "chunks")
        return [{key: row[key] for key in keys} for row in index.files()]

    # The page sends a number, never a path. So nobody can ask for a file that is not in the list.
    def row_of(file: int) -> dict:
        rows = index.files()
        if not 0 <= file < len(rows):
            raise HTTPException(404, "No such file")
        return dict(rows[file])

    @app.post("/api/ask")
    def answer(body: AskBody) -> StreamingResponse:
        """One JSON object per line: the sources at once, the text as it is written, the result."""
        path = None if body.file is None else row_of(body.file)["path"]
        steps = ask_in_steps(index, models, body.question, path)
        chunks = next(steps)  # an empty index or a missing model still gets a proper error status
        # Paths stay on the server. The page refers to a file by its place in the list.
        order = {row["path"]: n for n, row in enumerate(index.files())}
        sources = [
            {
                "number": n,
                "file": order[c.path],
                "name": c.name,
                "page": c.page,
                "place": c.place,
                "text": c.text,
            }
            for n, c in enumerate(chunks, start=1)
        ]

        def lines() -> Iterator[str]:
            yield json.dumps({"sources": sources}) + "\n"
            text = ""
            try:
                for step in steps:
                    if isinstance(step, Answer):
                        cited = {chunks.index(c) + 1: passage(step.text, c) for c in step.cited}
                        result = {"text": step.text, "found": step.found, "passages": cited}
                        yield json.dumps({"result": result}) + "\n"
                    else:
                        text += step
                        # The code word for "no answer" is not meant for people.
                        if not NOT_FOUND.startswith(text.strip()[: len(NOT_FOUND)]):
                            yield json.dumps({"draft": text}) + "\n"
            except ModelError as error:
                yield json.dumps({"error": str(error)}) + "\n"

        return StreamingResponse(lines(), media_type="application/x-ndjson")

    @app.get("/api/files/{file}/pages/{page}")
    def page_image(file: int, page: int, passage: str = "") -> Response:
        row = row_of(file)
        if not 1 <= page <= row["pages"]:
            raise HTTPException(404, "No such page")
        path = Path(row["path"])
        if not path.exists():
            raise HTTPException(404, "The file has moved or been deleted since it was indexed")
        buffer = io.BytesIO()
        page_with_passage(path, page, passage).save(buffer, "PNG")
        return Response(buffer.getvalue(), media_type="image/png")

    return app
