"""A small local web page: ask, read the answer, and look at the page it came from."""

import io
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .answer import ask
from .extract import render_page
from .index import Index, IndexNotReady
from .models import ModelError, OllamaModels


class AskBody(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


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
        return [{"name": r["name"], "pages": r["pages"]} for r in index.files()]

    @app.post("/api/ask")
    def answer(body: AskBody) -> dict:
        result = ask(index, models, body.question)
        # Paths stay on the server. The page refers to a file by its place in the list.
        order = {row["path"]: n for n, row in enumerate(index.files())}
        return {
            "text": result.text,
            "found": result.found,
            "sources": [
                {
                    "number": n,
                    "file": order[c.path],
                    "name": c.name,
                    "page": c.page,
                    "place": c.place,
                    "text": c.text,
                    "cited": c in result.cited,
                }
                for n, c in enumerate(result.retrieved, start=1)
            ],
        }

    @app.get("/api/files/{file}/pages/{page}")
    def page_image(file: int, page: int) -> Response:
        rows = index.files()
        if not (0 <= file < len(rows) and 1 <= page <= rows[file]["pages"]):
            raise HTTPException(404, "No such page")
        path = Path(rows[file]["path"])
        if not path.exists():
            raise HTTPException(404, "The file has moved or been deleted since it was indexed")
        buffer = io.BytesIO()
        render_page(path, page, scale=2).save(buffer, "PNG")
        return Response(buffer.getvalue(), media_type="image/png")

    return app
