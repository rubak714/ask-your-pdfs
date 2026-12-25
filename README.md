<div align="center">

# Ask your PDFs

### Ask a question, get the answer, and see the page it came from.

It runs on your own computer with [Ollama](https://ollama.com). No API key, and no file is uploaded anywhere.

![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
[![CI](https://github.com/rubak714/ask-your-pdfs/actions/workflows/ci.yml/badge.svg)](https://github.com/rubak714/ask-your-pdfs/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-0b5c56)](LICENSE)

[Quick start](#-quick-start) ·
[What it does](#-what-it-does) ·
[By the numbers](#-by-the-numbers) ·
[How it works](#-how-it-works) ·
[Who did what](#-how-this-was-built-honestly)

</div>

<p align="center"><img src="docs/screenshot.png" alt="The web page: a question about a tenant notice, the answer with numbered sources, and the scanned page it came from" width="900"></p>

## 👋 Hi, I am Rubaiya

I am a Master's graduate in IT, based in Germany, with a passion for machine learning and IT
infrastructure. This project sits between the two: a language model that has to run on
ordinary hardware, and has to show where its answers come from.

> **To be clear from the start:** Claude, an AI assistant, wrote the code, the tests and this
> README. I chose the project and set the direction. The details are in
> [How this was built](#-how-this-was-built-honestly).

## 🚀 Quick start

You need Python 3.11 or newer, [Ollama](https://ollama.com/download), and about 4 GB of free disk space.

```bash
ollama pull llama3.2:3b
ollama pull nomic-embed-text

git clone https://github.com/rubak714/ask-your-pdfs.git
cd ask-your-pdfs
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .

askpdf index samples             # three small fictional PDFs, one of them a scan
askpdf ask "What does error E24 mean?"
```

```text
Error E24: water does not drain. [1]

Sources
  [1] dishwasher-manual.pdf, page 4
```

Then point it at your own folder and open the web page:

```bash
askpdf index ~/Documents/manuals
askpdf serve                     # http://127.0.0.1:8000
```

## 🧰 What it does

| What | In practice |
|---|---|
| **Cites the page** | Every source is a file name and a page number. The web page shows the page itself next to the answer |
| **Reads scans** | A page without a text layer goes through OCR on your computer |
| **Searches two ways** | By meaning, for questions in your own words, and by keyword, for names and error codes |
| **Can say no** | If the retrieved pages do not hold the answer, it is told to say so instead of guessing |
| **Checks the citations** | If the model cites the wrong excerpt, the citation moves to the one whose words match. An answer without any source gets a warning |
| **Updates quickly** | Indexing again skips unchanged files and forgets deleted ones |
| **Measures itself** | `askpdf eval` scores it on questions with known answers |

## 📊 By the numbers

The test file is the [Apache HTTP Server manual](https://archive.apache.org/dist/httpd/docs/):
1,125 pages, 3,536 chunks. The questions are in [`eval/httpd.jsonl`](eval/httpd.jsonl): 30 with
a known page and answer, and 8 that the manual cannot answer.

**Is the right page found?** (30 questions)

| Search | Right page first | In top 3 | In top 5 | MRR@10 |
| --- | --- | --- | --- | --- |
| By meaning only | 70% | 87% | 90% | 0.79 |
| By keyword only | 57% | 83% | 93% | 0.71 |
| **Both, merged (used here)** | **77%** | **90%** | **93%** | **0.84** |

MRR is the average of 1 divided by the position of the first right result, so 1.00 means always first.

**Is the answer right?** (all 38 questions, `llama3.2:3b`)

| Measure | Result |
| --- | --- |
| Answer contains the expected fact | 21 of 30 (70%) |
| Answer cites a right page | 24 of 30 (80%) |
| Says "not found" when the manual has no answer | 8 of 8 |
| Typical time per answer on 4 CPU cores, no GPU | 12 s |

So the search is better than the small model that reads its results. In 7 of the 9 wrong answers the
right page had been found, and the model misread it or gave up. That is why the page is always shown.

> [!NOTE]
> **The small print.** 30 questions is a small test, and results move by a question or two between
> runs. The questions were written by Claude from pages it had read. After the first run, two missing
> page labels were added to the question file, the prompt was changed to ask for citations more
> clearly, and the citation check was added. Those changes were judged on these same questions, so
> expect somewhat lower numbers on new ones. On the three small sample files it got all 16 questions
> right, but those are easy. Every answer is in [`eval/results`](eval/results). The times there are
> lower than 12 s because Ollama had cached the prompts from an earlier run. The two models came
> from Docker Hub's builds (`ai/llama3.2:3B-Q4_K_M` and `ai/nomic-embed-text-v1.5`), because ollama.com
> was not reachable from the test machine, so `ollama pull` itself was not tested.

<details>
<summary><b>Run it yourself</b></summary>

```bash
python scripts/get_eval_corpus.py                   # 4 MB from archive.apache.org
export ASKPDF_INDEX_DIR=.askpdf/httpd               # keep it apart from your own files
askpdf index eval/corpus                            # 17 minutes on 4 CPU cores, other work included
askpdf eval eval/httpd.jsonl                        # retrieval only, a few seconds
askpdf eval eval/httpd.jsonl --answers              # about 10 minutes on 4 CPU cores
```

To test your own files, write a question file in the same format. The format is explained at the
top of [`askpdf/evaluate.py`](askpdf/evaluate.py).
</details>

## 🗺️ How it works

```mermaid
flowchart LR
    P[PDF pages] --> T[Text, or OCR for scans] --> C[Chunks, never across pages]
    C --> V[(Chroma: meaning)]
    C --> K[(SQLite: keywords)]
    Q[Question] --> V & K
    V & K --> M[Merge both rankings] --> L[Chat model reads the top 5] --> A[Answer with checked citations]
```

- **A chunk never crosses a page**, so each one has exactly one page to cite. The price: a sentence
  that runs over a page break is cut in two.
- **The two rankings are merged by position** (reciprocal rank fusion), because a vector distance
  and a keyword score cannot be compared directly.
- **Ligatures are spelled out.** The Apache manual stores "file" with a single "ﬁ" character, so a
  keyword search for "file" would have missed it.

**When an answer looks wrong,** look at what was retrieved before blaming the model:

```bash
askpdf chunks "your question"
```

If the right page is not in the list, the search failed. If it is there, the model misread it, and a
larger one may help: `ASKPDF_CHAT_MODEL=<model> askpdf ask "..."`.

## ⚠️ Good to know

- Small models make mistakes. The page is shown so that you can check.
- Page numbers count from the start of the file, as PDF viewers do. The number printed on the page can differ.
- Tables and multi-column pages can come out of a PDF in a confusing order.
- OCR handles printed text in Latin letters. Handwriting was not tested.
- The index in `.askpdf/` holds the text of your files. Treat it like the files themselves.
- `askpdf` only talks to Ollama. Ollama itself may contact ollama.com, for example to look for updates.

## 🧑‍💻 How this was built (honestly)

| Job | 🤖 Claude | 🙋 Me |
|---|:---:|:---:|
| Picked the project, from a guide of weekend coding projects | | ✅ |
| Asked for it to go further than the guide | | ✅ |
| Chose the [coding guidelines](CLAUDE.md) it had to follow | | ✅ |
| Set the rule that this page says honestly who did what | | ✅ |
| Chose the extra features: keyword search, OCR, the web page, checked citations | ✅ | |
| Wrote the code, the tests and this README | ✅ | |
| Wrote the test questions and ran the measurements, on a cloud Linux machine | ✅ | |
| Ran it on my own laptop | | not yet |

The general part of `CLAUDE.md` comes from
[andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) (MIT).

## ✅ Tests

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check . && pytest
```

The tests use a stand-in for Ollama, so they need no models. The sample PDFs are fictional and come
from [`scripts/make_samples.py`](scripts/make_samples.py).

## License

[MIT](LICENSE)
