# Ask your PDFs

**Ask your own PDFs a question. Get the answer, and see the sentence marked in yellow on its page.**
Everything runs on your own computer. No upload, no key, no costs.

**[▶️ Open the live demo](https://rubak714.github.io/demo/ask-your-pdfs/)** · [🎓 The AI ideas in simple words](docs/AI_LESSONS.md) · [📊 Results](docs/results.md)

The demo needs no installation. It shows recorded answers of the real model about three invented files.

[![CI](https://github.com/rubak714/ask-your-pdfs/actions/workflows/ci.yml/badge.svg)](https://github.com/rubak714/ask-your-pdfs/actions/workflows/ci.yml)
![Python 3.11 or newer](docs/badges/python.svg)
![Ollama on this computer](docs/badges/ollama.svg)
![Qwen3 4B writes the answer](docs/badges/qwen3.svg)
![Chroma finds the meaning](docs/badges/chroma.svg)
![SQLite finds the word](docs/badges/sqlite.svg)
![FastAPI web page](docs/badges/fastapi.svg)
![Tested on Linux and Windows](docs/badges/systems.svg)
[![License: MIT](docs/badges/license.svg)](LICENSE)

![The web page: four coloured numbers, a question, the answer with a numbered source, and the scanned page with the sentence marked in yellow](docs/screenshots/answer.png)

> [!IMPORTANT]
> The model is small and makes mistakes. That is why every answer shows its page. Claude, an AI assistant,
> wrote most of this project. [Who did what](#-who-did-what) says it openly.

## 🌍 The real problem, and who it helps

Many answers are already written down, in a manual, a contract or an old letter. **People lose time looking for
them.** A normal search needs the exact word, and it cannot read a photo of a page. A chatbot is quick, but it
often does not show where its answer comes from, and private files should not go to a stranger's computer.

Four examples:

<table>
<tr><th width="200">Who</th><th width="320">The problem today</th><th width="320">What this helps with</th></tr>
<tr><td>🔧 A service technician</td><td>The error code is somewhere in a manual with 1,000 pages.</td><td>Ask for the code and see the page with the sentence marked.</td></tr>
<tr><td>👩‍💼 An HR team</td><td>People ask the same questions about holidays and sick leave every week.</td><td>People ask the handbook. HR answers only the difficult cases.</td></tr>
<tr><td>🏠 A property manager</td><td>Old letters are scans. The search of a PDF viewer finds nothing in a photo.</td><td>The words in the photo are read, so scans can be searched too.</td></tr>
<tr><td>⚖️ A company with secrets</td><td>Contracts must not be uploaded to a chatbot on the internet.</td><td>The files, the questions and the answers stay on one computer.</td></tr>
</table>

**The value for a business:** less time spent searching, fewer repeated questions, and answers that can be
checked. No fee is paid per question.

No company uses this yet, so I do not claim any saved hours. An honest test would be easy: take ten real
questions, and stop the time with this tool and without it.

## 🧒 How I would explain it to a 10-year-old

Imagine a very, very thick book. You want to know one small thing. Where is it?

You have a little robot. The robot reads the whole book. Then you ask it:

> **"When can I use the lift again?"**

1. 🔍 The robot looks for the five best places in the book.
2. 📖 It reads these five places again, slowly.
3. 💬 It tells you the answer: "On 26 April."
4. 🖍️ It opens the book and paints the line yellow. "Look, it says so here!"

Why the yellow line? Because the robot is sometimes wrong. With the yellow line, you can look for yourself.

And if the answer is not in the book? Then the robot should say: **"I could not find that."** It should not make
something up.

One more thing: the robot lives in your room. It never shows your book to anyone else.

## ✨ What it does

It answers a question, shows the page, and says no when the files do not hold the answer. It works on the
command line and in the browser.

<table>
<tr><th width="200">I want to</th><th width="320">I type</th><th width="320">What I get</th></tr>
<tr><td>ask a question</td><td><code>askpdf ask "What does E24 mean?"</code></td><td>The answer, the file and the page.</td></tr>
<tr><td>ask only one file</td><td><code>askpdf ask "..." --file dishwasher</code></td><td>An answer from this file only.</td></tr>
<tr><td>use the web page</td><td><code>askpdf serve</code></td><td>The page from the picture above.</td></tr>
<tr><td>see what it has read</td><td><code>askpdf files</code></td><td>All files, with their number of pages.</td></tr>
<tr><td>find out why an answer is wrong</td><td><code>askpdf chunks "..."</code></td><td>The five pieces of text the model got. <a href="docs/TROUBLESHOOTING.md">More help</a></td></tr>
</table>

Here are two more pictures. On the left I ask only one file. On the right the answer is in none of the files.

<table>
<tr><th width="420">One file only</th><th width="420">No answer in the files</th></tr>
<tr><td><img src="docs/screenshots/one-file.png" alt="A narrow window in dark colours: a question to one file, the answer and its source" width="390"></td><td><img src="docs/screenshots/not-found.png" alt="The page says: I could not find that in your files, and shows the closest pages" width="390"></td></tr>
</table>

## 🧩 How it works

There are two parts. First the files are read, once. Then every question goes from left to right.

![Block diagram: files are read once and stored by meaning and by keyword, a question is searched both ways, a local model answers from five pieces of text, and the source is checked and marked](docs/diagrams/how-it-works.svg)

1. **Read.** It takes the text of each page. If a page is only a photo, it reads the words in the photo.
2. **Search two ways.** One search looks for the meaning, the other one for the exact word.
3. **Answer.** The model gets only the five best pieces of text, not the whole file.
4. **Check.** The program compares the source with the answer. If another piece fits better, it changes the source.
5. **Show.** It paints the sentence yellow.

More about it: [the parts](docs/ARCHITECTURE.md) and [six decisions, each with its price](docs/adr).

## 🧠 The AI ideas inside

This project is a **RAG** system: the model looks things up first, and then answers. Here is one of its ideas. Neither
search put the right page on top, and both together did:

![A real question from the exam: the right page is second in the search by meaning and third in the search by word. After merging it is first](docs/diagrams/two-lists.svg)

<table>
<tr><th width="200">Idea</th><th width="320">In simple words</th><th width="320">Read more</th></tr>
<tr><td>RAG</td><td>An exam with an open book.</td><td><a href="docs/AI_LESSONS.md#1-rag-an-exam-with-an-open-book">Lesson 1</a></td></tr>
<tr><td>Embeddings</td><td>A map where similar meanings live close together.</td><td><a href="docs/AI_LESSONS.md#3-embeddings-a-map-of-meaning">Lesson 3</a></td></tr>
<tr><td>Hybrid search</td><td>Two detectives compare their lists.</td><td><a href="docs/AI_LESSONS.md#4-hybrid-search-two-detectives">Lesson 4</a></td></tr>
<tr><td>Guardrails</td><td>Normal code checks what the model wrote.</td><td><a href="docs/AI_LESSONS.md#6-guardrails-do-not-trust-check">Lesson 6</a></td></tr>
<tr><td>Evals</td><td>A driving test for the AI, after every change.</td><td><a href="docs/AI_LESSONS.md#7-evals-an-exam-for-the-ai">Lesson 7</a></td></tr>
</table>

Each lesson ends with an interview question and a short answer.

## 📊 Results, with their limits

A good feeling is not enough. So the tool had to take an exam: a real manual with 1,125 pages, 30 questions with
a known answer, and 8 questions the manual cannot answer.

![Four numbers and four charts about search, pieces of text, models and languages. The results page has the same numbers as tables](docs/diagrams/results.svg)

The most important numbers, in simple words:

<!-- results:start -->
<table>
<tr><th width="260">Question</th><th width="260">Result</th><th width="320">In simple words</th></tr>
<tr><td>Is the right page among the five it reads?</td><td><b>97%</b></td><td>Almost always.</td></tr>
<tr><td>Is the answer right?</td><td><b>26 of 30</b></td><td>About one in eight is wrong or missing.</td></tr>
<tr><td>Is the right page shown?</td><td><b>28 of 30</b></td><td>So you can check the answer yourself.</td></tr>
<tr><td>Does it say no when it should?</td><td><b>8 of 8</b></td><td>It did not invent one here.</td></tr>
<tr><td>How long does one answer take?</td><td><b>22 seconds</b></td><td>On 4 CPU cores.</td></tr>
<tr><td>What about German questions?</td><td><b>53%, or 83% with another search model</b></td><td>The first model knows English best. The second knows both.</td></tr>
<tr><td>Does it obey an order in a PDF?</td><td><b>hidden text: 0 of 7, printed text: 3 of 7</b></td><td>Invisible text is left out. Printed tricks can still work.</td></tr>
</table>
<!-- results:end -->

**Be careful with these numbers.** It is one manual and few questions, so one or two answers more can be luck.
Claude wrote the questions. A script writes the numbers into this page, nobody types them.

See [all results and every wrong answer](docs/results.md), and [how to repeat the test](docs/TEST_RESULTS.md).

## 🧰 Tools, and why each one

Every tool has one job. If I cannot say what a tool is for, it should not be here.

<table>
<tr><th width="200">Tool</th><th width="320">Its job here</th><th width="320">Why this one</th></tr>
<tr><td><a href="https://ollama.com">Ollama</a></td><td>Runs the language model on my computer.</td><td>No key, no costs, and no file leaves the house.</td></tr>
<tr><td><a href="https://ollama.com/library/qwen3">Qwen3 4B</a></td><td>Reads five pieces of text and writes the answer.</td><td>The better of two models in the test, and it fits on a laptop.</td></tr>
<tr><td><a href="https://docs.trychroma.com/">Chroma</a></td><td>Finds text with the same meaning.</td><td>"Holiday" also finds "paid leave".</td></tr>
<tr><td><a href="https://www.sqlite.org/fts5.html">SQLite</a></td><td>Finds the exact word.</td><td>A code like "E24" has no meaning, it is only a name.</td></tr>
<tr><td><a href="https://github.com/RapidAI/RapidOCR">RapidOCR</a></td><td>Reads the words in a photo of a page.</td><td>It works without the internet.</td></tr>
<tr><td><a href="https://pypdf.readthedocs.io/">pypdf</a> and <a href="https://github.com/pypdfium2-team/pypdfium2">pypdfium2</a></td><td>Take the text out of a PDF, and draw the page as a picture.</td><td>The picture shows what a person really sees. This finds hidden text.</td></tr>
<tr><td><a href="https://fastapi.tiangolo.com/">FastAPI</a></td><td>Runs the small web page.</td><td>Small, and easy to test.</td></tr>
<tr><td><a href="https://github.com/rubak714/ask-your-pdfs/actions">GitHub Actions</a></td><td>Runs all tests after every change.</td><td>It checks Linux and Windows, not only one computer.</td></tr>
</table>

**One tool is missing on purpose.** With an MCP server, an assistant like Claude could search these files. But then
pieces of private files would go to the internet, and this project promises the opposite.

## 🚀 Try it yourself

You need [Python](https://www.python.org/downloads/) 3.11 or newer, [Ollama](https://ollama.com/download), and about
4 GB of free space.

**1. Get the two models.** The first one writes, the second one searches.

```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama pull nomic-embed-text
```

**2. Get the program.**

```bash
git clone https://github.com/rubak714/ask-your-pdfs
cd ask-your-pdfs
python -m venv .venv
source .venv/bin/activate          # Git Bash on Windows: source .venv/Scripts/activate
pip install -e .
```

**3. Ask the three sample files.** They are invented, and one of them is a scan.

```bash
askpdf check                       # is everything ready?
askpdf index samples               # read the files
askpdf ask "What does error E24 mean?"
```

```text
Error E24 means water does not drain. This requires cleaning the filter and checking the drain hose for a blockage [1].

Sources
  [1] dishwasher-manual.pdf, page 4
```

**4. Use your own files.** Then open <http://127.0.0.1:8000>.

```bash
askpdf index ~/Documents/manuals
askpdf serve
```

<details>
<summary>🇩🇪 For German questions, use another search model</summary>

It finds the right page much more often. It needs its own index:

```bash
ollama pull embeddinggemma
export ASKPDF_EMBED_MODEL=embeddinggemma
export ASKPDF_INDEX_DIR=.askpdf-german
askpdf index ~/Documents/manuals
```

</details>

<details>
<summary>🧪 Run the tests, or try to fool the model</summary>

```bash
pip install -e ".[dev]"
pytest                             # needs no model
python scripts/try_injections.py   # puts orders into a PDF, needs both models
python scripts/compare_runs.py eval/results/llama3.2-3b/samples.json eval/results/qwen3-4b/samples.json
python scripts/build_demo.py build/demo  # the web page of the live demo
```

</details>

## 🎓 What I learned, and my proof

These mistakes really happened in this project, and all of them are fixed. They taught more than the parts that
worked at once.

<table>
<tr><th width="200">What went wrong</th><th width="320">Why</th><th width="320">The lesson</th></tr>
<tr><td><a href="docs/incident-reports/01-the-wrong-page.md">A right answer showed the wrong page</a></td><td>The small model mixed up the numbers of its sources.</td><td>Check every source. Do not only trust it.</td></tr>
<tr><td><a href="docs/incident-reports/02-the-missing-last-page.md">The last page did not exist</a></td><td>An empty page was not counted.</td><td>Test with ugly files, not only with nice ones.</td></tr>
<tr><td><a href="docs/incident-reports/03-the-interrupted-file.md">A file could get lost</a></td><td>The old text was deleted before the new text was ready.</td><td>Do the slow work first. Change things last.</td></tr>
<tr><td><a href="docs/incident-reports/04-the-flattering-exam.md">The test was too easy</a></td><td>The questions had been used for practice before.</td><td>Keep some new questions for the real test.</td></tr>
</table>

The longer story, with the wrong turns: [Engineering Footprints](docs/FOOTPRINTS.md).

**My own proof:** I have not run this project on my own laptop yet. Ten steps are waiting in my
[learning journal](docs/LEARNING_JOURNAL.md). I add a date and a picture only after I have done a step myself.

## 🚧 What is left

- **My decisions:** three open questions about models and safety, [with the numbers](docs/MY_DECISIONS.md).
- **My part:** run it on my laptop, test it with files of my own, and explain one wrong answer.
- **It cannot sum up a whole file.** It only sees five pieces of text at a time.
- **It forgets.** Every question starts from zero, so "and after that?" does not work.
- **Difficult tables confuse it,** and handwriting was never tested.
- **The index is not locked.** The folder `.askpdf` holds the text of your files, so protect it like the files.

All of them: [limits](docs/LIMITATIONS.md) and [security](SECURITY.md).

<details>
<summary>📁 Folders in this repository</summary>

```
askpdf/        the program
samples/       three invented PDFs
eval/          the exam questions, and every measured answer
scripts/       experiments, and the scripts that draw the results and badges
tests/         automatic tests
docs/          longer explanations, pictures and results
```

</details>

## 🙋 Who did what

I am Rubaiya, a Master's graduate in IT, based in Germany, with a passion for machine learning and IT
infrastructure. I say openly which part is mine and which is not.

<table>
<tr><th width="200">Part</th><th width="320">Who</th><th width="320">Proof</th></tr>
<tr><td>The idea and the rules</td><td>🙋 Rubaiya</td><td>I chose the project, and asked for honest credits and this format.</td></tr>
<tr><td>The code, the tests and the texts</td><td>🤝 Claude</td><td><a href="https://github.com/rubak714/ask-your-pdfs/actions">Tests</a> and <a href="docs/results.md">results</a></td></tr>
<tr><td>The measurements</td><td>🤝 Claude, on a cloud computer</td><td><a href="eval/results">Every answer is stored</a></td></tr>
<tr><td>Three open choices, with a reason</td><td>🙋 Rubaiya, not done yet</td><td><a href="docs/MY_DECISIONS.md">My decisions</a></td></tr>
<tr><td>Running and checking it on my own laptop</td><td>🙋 Rubaiya, not done yet</td><td><a href="docs/LEARNING_JOURNAL.md">My learning journal</a></td></tr>
</table>

The [full list](docs/AI_ASSISTANCE.md) has more lines. "Not done yet" changes only when it is true.

🤝 **Credit to Claude:** thank you to Claude, the AI assistant from Anthropic, for designing and building this
project with me. The rules for the code are based on
[andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills). License: [MIT](LICENSE).
