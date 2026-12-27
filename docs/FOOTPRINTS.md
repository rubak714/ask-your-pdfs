# 👣 Rubaiya's Engineering Footprints

A finished project shows the answer. This page shows the way there: the questions, the wrong turns and
the arguments. Every claim links to a test, a report or a commit.

> [!NOTE]
> Where it says "I", it was my decision or my question. Claude, an AI assistant, ran the experiments and
> wrote this page from the records of the project. My own runs are in the
> [learning journal](LEARNING_JOURNAL.md).

| | |
|---|---|
| 🌱 [Curiosity Before Code](#-curiosity-before-code) | 🏛️ [The Failure Museum](#%EF%B8%8F-the-failure-museum) |
| 🕵️ [The Inner Detective](#%EF%B8%8F-the-inner-detective) | 🌩️ [What If Everything Breaks?](#%EF%B8%8F-what-if-everything-breaks) |
| 💬 [Claude Suggested. Rubaiya Questioned](#-claude-suggested-rubaiya-questioned) | 🏢 [If This Were My Company's Archive](#-if-this-were-my-companys-archive) |
| 🎒 [Good to Know Before Starting](#-good-to-know-before-starting) | |

## 🌱 Curiosity Before Code

Five questions that got an experiment instead of an opinion.

| Question | Tempting answer | What the experiment said |
|---|---|---|
| Is search by meaning enough? | yes, it is the modern way | [no: right page first in 70%, with keywords added in 77%](results.md) |
| Does a file with joined letters like "ﬁ" ruin the keyword search? | surely, 2,810 times "ﬁle" in one manual | [hardly: 15 instead of 16 of 30 questions have the right page first](../scripts/try_ligatures.py) |
| Is the bigger model much better? | yes, 27 against 21 | [maybe a little, 26 against 24 on new questions](incident-reports/04-the-flattering-exam.md) |
| Can I ask an English manual in German? | yes, the model speaks German | [not with the default setting, the search fails first](results.md#-what-happens-with-german-questions) |
| Can a PDF give orders? | no, the prompt forbids it | [yes, three of seven tricks worked. Hidden text is now left out, printed tricks still work](results.md#%EF%B8%8F-what-if-a-pdf-gives-orders) |

The second one is my favourite kind of result: a good theory, fixed with one line of code, that turned
out to matter much less than expected.

## 🏛️ The Failure Museum

Real defects of this project. Nothing here was staged.

| Exhibit | What it looked like | What it really was | Found by |
|---|---|---|---|
| 📍 [**The confident finger**](incident-reports/01-the-wrong-page.md) | a correct answer with a source | the number of another source | reading the answers, not only the score |
| 📄 [**The page that did not count**](incident-reports/02-the-missing-last-page.md) | "No such page" | a blank page, left out of the count | a test with a rude file |
| 🕳️ [**The gap in the middle**](incident-reports/03-the-interrupted-file.md) | nothing at all | old text deleted before the new one was ready | asking what happens if Ollama stops here |
| 🎓 [**The flattering exam**](incident-reports/04-the-flattering-exam.md) | a clear winner | questions the tool had practised with | 38 new questions |
| 👯 **The twins** | an answer built on five places | the same page twice, from a copy in another folder | indexing a folder with a copy |

They have one thing in common: before each discovery, **everything looked fine**.

## 🕵️ The Inner Detective

Somebody says "the answer is wrong". The first suspect is always the model, and it is often innocent:

```mermaid
flowchart LR
  A[Wrong answer] --> B[Was the file read?] --> C[Was the page found?] --> D[Did the model<br/>read it correctly?] --> E[Is the citation right?]
  classDef a fill:#FEE2E2,stroke:#B91C1C,color:#111827
  classDef b fill:#DBEAFE,stroke:#1D4ED8,color:#111827
  class A a
  class B,C,D,E b
```

Four of the 30 new questions went wrong with the default model. In one case the search had lost the page.
In three it was there: once the model overlooked it, once it copied the wrong number, and once the answer was
right and the grading too strict. The whole tree: [troubleshooting](TROUBLESHOOTING.md)

## 🌩️ What If Everything Breaks?

| Forced on purpose | Before | Now |
|---|---|---|
| Ollama stops while a changed file is read again | the old text was gone too | the old version answers until the new one is complete |
| The run is interrupted in a long file | half a file took places in the search | no trace of it, and the next run starts that file again |
| Ollama stops in the middle of an answer | an error, without the sources | the page says so and keeps the sources |
| One broken PDF in a folder | already right | it is skipped with the reason, the others are read |
| Two files swap their names | both were lost | both are found |

Each row is a test in [`tests/`](../tests).

**What still breaks it:** a full disk while the index is written, and deleting `.askpdf` by hand. Then the
files have to be indexed again. The PDFs themselves are only read, never changed.

## 💬 Claude Suggested. Rubaiya Questioned

Claude wrote the code. These are the moments where I changed the direction.

| What Claude had done | What I said | What changed |
|---|---|---|
| started to build | use [these guidelines](../CLAUDE.md) | the code was checked against them: no guesses, nothing that nobody asked for |
| finished a working version | keep working on it | 38 new questions, which showed that the first result was too kind |
| listed itself as a co-author of the commits | remove that | the credit is where a reader sees it, in the last section of the README |
| called four commits finished | that is not enough, show proof and change the little things | looking again found blank pages, copies, interrupted files and swapped names |

The last row is the most useful one. All tests were green, and the defects were there.

## 🏢 If This Were My Company's Archive

This tool would not be ready. This is the order in which it would have to grow up, and why.

| | Step | The risk it removes |
|---|---|---|
| 1 | Decide who may read which file, and filter **before** the search | an intern asks about salaries and gets an answer |
| 2 | Collect 100 real questions from real people | the exam was written by the one who built the tool |
| 3 | Let a person check files from strangers first | orders to the model, printed in normal letters |
| 4 | Encrypt the index | one copied folder is the whole archive |
| 5 | Note which version of a contract was read | a correct answer from an outdated file |
| 6 | Only then buy a graphics card | fast wrong answers |

What I would **not** do: let the answer decide something by itself. It points to a page, and a person reads
the page.

## 🎒 Good to Know Before Starting

1. **When the answer is wrong, look at the search first.** The model can only read what it was given.
2. **A source that nobody checks is decoration.**
3. **Test questions wear out.** Once they helped to decide something, take new ones.
4. **Sample files are polite.** Real ones have blank pages, copies and broken numbering.
5. **"I could not find that" is a good answer.** It took more work than most of the others.
6. **A privacy promise needs a line of code,** not only a line in the README.
