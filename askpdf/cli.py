"""Command line interface."""

import argparse
import json
import sys
from pathlib import Path

from .answer import ask
from .config import Settings
from .evaluate import (
    MODES,
    answer_table,
    load_questions,
    retrieval_table,
    score_answers,
    score_retrieval,
)
from .index import Index, IndexNotReady
from .models import ModelError, OllamaModels


def show_progress(name: str, done: int, total: int) -> None:
    """A line that rewrites itself. A long manual takes minutes, and silence looks like a crash."""
    if sys.stderr.isatty():
        end = "\r" if done < total else "\r\033[K"
        print(f"reading  {name}: {done / total:4.0%}", end=end, file=sys.stderr, flush=True)


def cmd_check(args, index, models) -> int:
    installed = models.installed()
    print("ok       Ollama is running")
    missing = 0
    for name in (index.settings.chat_model, index.settings.embed_model):
        # Ollama adds ":latest" to a name without a tag.
        if name in installed or f"{name}:latest" in installed:
            print(f"ok       {name}")
        else:
            missing += 1
            print(f"missing  {name}. Run: ollama pull {name}")
    files = index.files()
    pages = sum(f["pages"] for f in files)
    print(f"index    {len(files)} files, {pages} pages in {index.settings.index_dir}")
    return 1 if missing else 0


def cmd_index(args, index, models) -> int:
    report = index.sync(Path(args.path), log=print, progress=show_progress)
    print(
        f"\n{report.added} indexed, {report.unchanged} unchanged, "
        f"{report.copies} copies, {report.removed} removed, {report.failed} skipped"
    )
    return 1 if report.failed else 0


def cmd_files(args, index, models) -> int:
    files = index.files()
    if not files:
        print("Nothing is indexed yet. Run: askpdf index path/to/your/pdfs")
        return 0
    print("pages  by OCR  chunks  file")
    for f in files:
        print(f"{f['pages']:5}  {f['ocr_pages']:6}  {f['chunks']:6}  {f['name']}")
    return 0


def cmd_ask(args, index, models) -> int:
    answer = ask(index, models, args.question, index.find_file(args.file) if args.file else None)
    print(answer.text)
    if answer.cited:
        print("\nSources")
        for chunk in answer.cited:
            number = answer.retrieved.index(chunk) + 1
            print(f"  [{number}] {chunk.name}, {chunk.place}")
    elif answer.found:
        print("\nWarning: the model cited no source, so check this answer yourself.")
    return 0


def cmd_chunks(args, index, models) -> int:
    for number, chunk in enumerate(index.search(args.question, k=args.k, mode=args.mode), start=1):
        print(f"[{number}] {chunk.name}, {chunk.place}\n{chunk.text}\n")
    return 0


def cmd_eval(args, index, models) -> int:
    questions = load_questions(Path(args.questions))
    answerable = sum(q.answerable for q in questions)
    scores = {mode: score_retrieval(index, questions, mode) for mode in MODES}
    print(f"Retrieval, {answerable} questions\n\n{retrieval_table(scores)}\n")
    result = {"retrieval_ranks": {mode: s.ranks for mode, s in scores.items()}}
    if args.answers:
        result["answers"] = score_answers(
            index, models, questions, log=lambda line: print(line, file=sys.stderr)
        )
        print(f"Answers, {len(questions)} questions\n\n{answer_table(result['answers'])}\n")
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", "utf-8")
    return 0


def cmd_serve(args, index, models) -> int:
    import uvicorn

    from .web import create_app

    print(f"Open http://127.0.0.1:{args.port}")
    # Loopback only: anyone who can reach the server can read the indexed files.
    uvicorn.run(create_app(index, models), host="127.0.0.1", port=args.port, log_level="warning")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="askpdf", description="Ask questions about your PDFs.")
    commands = parser.add_subparsers(required=True, metavar="command")

    p = commands.add_parser("check", help="check that Ollama and both models are ready")
    p.set_defaults(run=cmd_check)

    p = commands.add_parser("index", help="index a PDF or a folder of PDFs")
    p.add_argument("path")
    p.set_defaults(run=cmd_index)

    p = commands.add_parser("files", help="list the indexed files")
    p.set_defaults(run=cmd_files)

    p = commands.add_parser("ask", help="answer a question and show the pages it came from")
    p.add_argument("question")
    p.add_argument("--file", help="search only in this file, part of its name is enough")
    p.set_defaults(run=cmd_ask)

    p = commands.add_parser("chunks", help="show what is retrieved, without asking the model")
    p.add_argument("question")
    p.add_argument("-k", type=int, default=5)
    p.add_argument("--mode", choices=MODES, default="hybrid")
    p.set_defaults(run=cmd_chunks)

    p = commands.add_parser("eval", help="measure retrieval on questions with known answers")
    p.add_argument("questions", help="a JSON Lines file, see eval/")
    p.add_argument("--answers", action="store_true", help="also run and grade the chat model")
    p.add_argument("--out", help="write every result to this JSON file")
    p.set_defaults(run=cmd_eval)

    p = commands.add_parser("serve", help="open the web page")
    p.add_argument("--port", type=int, default=8000)
    p.set_defaults(run=cmd_serve)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    settings = Settings()
    try:
        models = OllamaModels(settings)
        return args.run(args, Index(settings, models), models)
    except (ModelError, IndexNotReady, FileNotFoundError, ValueError) as error:
        print(f"askpdf: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
