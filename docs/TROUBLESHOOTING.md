# 🧯 Troubleshooting

## The answer looks wrong

Do not blame the model first. Look at what it was given:

```bash
askpdf chunks "your question"
```

```mermaid
flowchart TD
  A[The answer looks wrong] --> B{Is the right page in<br/>askpdf chunks?}
  B -- no --> C{Is the file in<br/>askpdf files?}
  C -- no --> C1[index it, and read the reason<br/>if it says skipped]
  C -- yes --> D{Is the text readable<br/>in askpdf chunks?}
  D -- no --> D1[bad scan or a wild table,<br/>open the page yourself]
  D -- yes --> E{Same language as<br/>the question?}
  E -- no --> E1[ask in the language of the file,<br/>or change the embedding model]
  E -- yes --> E2[ask only this file with --file,<br/>or use a word from the page]
  B -- yes --> F{Does the marked sentence<br/>say what the answer says?}
  F -- no --> F1[the model misread it,<br/>try a larger one]
  F -- yes --> F2[the answer matches the file,<br/>so check the file itself]
  classDef ask fill:#DBEAFE,stroke:#1D4ED8,color:#111827
  classDef act fill:#FEF3C7,stroke:#B45309,color:#111827
  classDef good fill:#DCFCE7,stroke:#15803D,color:#111827
  class A,B,C,D,E,F ask
  class C1,D1,E1,E2,F1 act
  class F2 good
```

## Something does not start

`askpdf check` looks at Ollama, both models and the index, and names the missing command.

| Message | Meaning | What helps |
|---|---|---|
| `Cannot reach Ollama` | the app is not running | start the app, or run `ollama serve` |
| `Model '...' is missing` | it has not been downloaded | the `ollama pull` command in the message |
| `Nothing is indexed yet` | no index in this folder | run `askpdf index` here, or go to the folder where you ran it |
| `This index was built with ...` | another embedding model, so the numbers do not fit together | delete the `.askpdf` folder and index again |
| `OLLAMA_HOST is ...` | Ollama is on another computer, and the text would go there | unset `OLLAMA_HOST` |
| `skipped ...: the file is password protected` | the PDF needs a password to open | save a copy without a password |
| `skipped ...: no text found` | every page is blank, or OCR could not read it | a better scan |

## It is slow

| What | Time on 4 CPU cores | What helps |
|---|---|---|
| The first answer after a break | about 10 seconds more | nothing, Ollama loads the model |
| Every answer | about 20 seconds | a graphics card, or `ASKPDF_CHAT_MODEL=llama3.2:3b` |
| Indexing 1,125 pages, the first time | about a quarter of an hour | do not ask questions at the same time |
| Indexing again | seconds | only changed files are read |
