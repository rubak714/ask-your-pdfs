# 🧩 Architecture

![Block diagram: reading the files once, answering a question every time, and four checks on the way](diagrams/how-it-works.svg)

## The parts

| File | Job |
|---|---|
| [`extract.py`](../askpdf/extract.py) | gives one text per page, from the text layer or with OCR |
| [`chunk.py`](../askpdf/chunk.py) | cuts a page into overlapping chunks of up to 900 characters |
| [`index.py`](../askpdf/index.py) | keeps Chroma and SQLite in step with the folder, searches both, merges the rankings |
| [`models.py`](../askpdf/models.py) | the only file that talks to Ollama, and refuses to do it over the network |
| [`answer.py`](../askpdf/answer.py) | builds the prompt, checks every citation, finds the sentence that proves the answer |
| [`highlight.py`](../askpdf/highlight.py) | marks that sentence on the picture of its page |
| [`evaluate.py`](../askpdf/evaluate.py) | scores search and answers on questions with known pages |
| [`cli.py`](../askpdf/cli.py), [`web.py`](../askpdf/web.py), [`page.html`](../askpdf/page.html) | the command line and the web page |

## What happens to one question

```mermaid
sequenceDiagram
  autonumber
  participant P as Web page
  participant S as askpdf
  participant I as Chroma and SQLite
  participant O as Ollama
  P->>S: question, and maybe one file
  S->>O: turn the question into numbers
  O-->>S: 768 numbers
  S->>I: same meaning? same words?
  I-->>S: 30 candidates from each
  S-->>P: the best 5, shown at once
  S->>O: rules, 5 excerpts, question
  loop while the model writes
    O-->>S: a few letters
    S-->>P: a few letters
  end
  S->>S: check every citation, find the proof
  S-->>P: the checked answer
  P->>S: picture of the page, please
  S-->>P: the page with the sentence marked
```

The text that appears while the model writes is a draft. The checked answer replaces it, so a citation
can still change in the last moment.

## What happens to one file

```mermaid
flowchart LR
  N[New or changed] -->|same content as another file| C[Copy, left out]
  N -->|broken, locked, no text| S[Skipped, with the reason]
  N -->|every chunk embedded| I[Indexed]
  I -->|content changed| N
  I -->|file deleted| D[Forgotten]
  classDef work fill:#DBEAFE,stroke:#1D4ED8,color:#111827
  classDef out fill:#FEF3C7,stroke:#B45309,color:#111827
  classDef good fill:#DCFCE7,stroke:#15803D,color:#111827
  class N work
  class C,S,D out
  class I good
```

The old version of a file stays searchable until the new one is complete.

## What is stored

Everything is in one folder, `.askpdf`, or the one that `ASKPDF_INDEX_DIR` names.

```mermaid
erDiagram
  FILES ||--|{ CHUNKS : "is cut into"
  CHUNKS ||--|| CHUNKS_FTS : "searched by word"
  CHUNKS ||--|| VECTORS : "searched by meaning"
  FILES {
    text path PK
    text name
    text sha256 "finds changes and copies"
    int pages
    int ocr_pages
  }
  CHUNKS {
    text id PK
    text path
    int page "exactly one"
    text label "the printed page number"
    text text
  }
  CHUNKS_FTS {
    text id
    text text
  }
  VECTORS {
    text id "in Chroma"
    float embedding "768 numbers"
  }
```
