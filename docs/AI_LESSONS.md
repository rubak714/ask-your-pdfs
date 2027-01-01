# 🎓 The AI ideas in this project

I made this page for the day before an interview. Each idea gets one plain sentence, one everyday picture, the
place in the code, and a number that was measured here. Claude wrote the first version. What I can explain
without this page is in my [learning journal](LEARNING_JOURNAL.md).

The whole project is one idea with a long name: **RAG**, retrieval-augmented generation.

```mermaid
flowchart LR
  Q([My question]) --> R[🔍 Retrieval<br/>find five good pieces of text]
  R --> A[📎 Augmented<br/>put them next to the question]
  A --> G[💬 Generation<br/>the model writes the answer]
  G --> C[🛡️ Check<br/>does the source fit?]
  C --> P([Answer with a yellow sentence])
  classDef s fill:#E0F2F1,stroke:#0F766E,color:#111827
  classDef w fill:#FEF3C7,stroke:#B45309,color:#111827
  class R,A,G s
  class C w
```

| Lesson | The idea | Where it lives |
|---|---|---|
| [1](#1-rag-an-exam-with-an-open-book) | RAG | [`answer.py`](../askpdf/answer.py) |
| [2](#2-chunks-small-pieces) | Chunking | [`chunk.py`](../askpdf/chunk.py) |
| [3](#3-embeddings-a-map-of-meaning) | Embeddings and vector search | [`models.py`](../askpdf/models.py), [`index.py`](../askpdf/index.py) |
| [4](#4-hybrid-search-two-detectives) | Hybrid search and rank fusion | `merge_rankings` in [`index.py`](../askpdf/index.py) |
| [5](#5-the-language-model-tokens-memory-and-temperature) | LLM, tokens, context window, temperature | [`models.py`](../askpdf/models.py) |
| [6](#6-guardrails-do-not-trust-check) | Guardrails and prompt injection | [`answer.py`](../askpdf/answer.py), [`extract.py`](../askpdf/extract.py) |
| [7](#7-evals-an-exam-for-the-ai) | Evals and regression checks | [`evaluate.py`](../askpdf/evaluate.py), [`compare_runs.py`](../scripts/compare_runs.py) |
| [8](#8-what-is-not-here-and-why) | Fine-tuning, reranking, agents | not in this project |

## 1. RAG: an exam with an open book

**In one sentence:** the model does not answer from memory, it first gets the right pages.

**Picture it:** in a closed-book exam you guess when you forgot something. In an open-book exam you look it up
and write down the page. RAG is the open-book exam.

**Why here:** the model has never seen your files, and it cannot learn them overnight. Looking them up works at once.

<details><summary>💼 Interview question: why RAG and not fine-tuning?</summary>

Fine-tuning changes how a model behaves. RAG changes what it can read right now. Files change often, and the
answer needs a page number. Fine-tuning gives no page number, and every changed file would need a new training.

</details>

## 2. Chunks: small pieces

**In one sentence:** a file is cut into short pieces, and only the best five go to the model.

**Picture it:** you do not hand a friend the whole cookbook. You hand over the one recipe card.

**Here:** a piece has up to 900 characters, overlaps a little with the next one, and never crosses a page. So each
piece has exactly one page to show.

**Measured:** with five pieces, the right page was there for [97% of the new questions](results.md).

<details><summary>💼 Interview question: what happens if chunks are too big or too small?</summary>

Too big: the important sentence drowns, and fewer pieces fit. Too small: a piece loses its context, for example "It
expires on 31 March" without saying what expires. The overlap helps when a fact sits on the edge.

</details>

## 3. Embeddings: a map of meaning

**In one sentence:** a text becomes a list of numbers, and similar meanings get similar numbers.

**Picture it:** a city map. "Holiday" and "paid leave" live in the same street, although they share no letters.
To search, the question gets a place on the map too, and its neighbours are the results.

**Here:** a second, small model makes the numbers, and Chroma finds the neighbours.

**Measured:** the map depends on the model that drew it. German questions about an English manual found the right page
in [53% of cases with one embedding model and in 83% with another](results.md#-what-happens-with-german-questions).

<details><summary>💼 Interview question: may I change the embedding model later?</summary>

Yes, but everything has to be indexed again. Numbers from two models are like two different maps: the same coordinates
mean different places. The program refuses to mix them, in `_check_model`.

</details>

## 4. Hybrid search: two detectives

**In one sentence:** one search looks for the meaning, one for the exact word, and a page that both like wins.

**Picture it:** two detectives each write a list of suspects. You cannot compare their feelings, but you can compare
the places on their lists.

![A real question from the exam: the right page is second in the search by meaning and third in the search by word. After merging it is first](diagrams/two-lists.svg)

This is a real question from the exam. Neither search had the right page on top, and both together did. (The
picture assumes that both lists mean the same piece of that page.) The formula is small: every list gives `1 / (60 + place)` points, and the points are added. It is called reciprocal rank
fusion.

**Measured:** right page first in 70% by meaning, in 53% by word, and in [77% with both](results.md).

<details><summary>💼 Interview question: does merging always help?</summary>

No. For "How long does an ident lookup wait before it times out?" both searches had the right page first, and after
merging it was second, because another piece was also high in both lists. It helps on average, and that is why I need an
exam and not one nice example.

</details>

## 5. The language model: tokens, memory and temperature

**In one sentence:** a large language model (LLM) predicts the next small piece of text, again and again.

| Word | In simple words | Here |
|---|---|---|
| Token | A piece of a word. Models read and write tokens, not letters. | The answer appears piece by piece. |
| Context window | How much the model can see at once. | 4,096 tokens: the rules, five pieces of text and the answer. |
| Temperature | How much the model may play with words. | 0, so the exam can be repeated. |
| 4B | The model has about 4 billion learned numbers. | Small enough for a laptop. |
| Quantization (Q4) | Those numbers are rounded, so the model needs less memory. | `q4_K_M` in the model name. |
| Hallucination | The model invents something that sounds right. | The reason for lessons 6 and 7. |

<details><summary>💼 Interview question: does temperature 0 stop hallucinations?</summary>

No. It only makes the model repeat itself. A wrong answer then comes out wrong every time. Good sources and a check
after the answer help more.

</details>

## 6. Guardrails: do not trust, check

**In one sentence:** normal code stands between the model and the person.

**Picture it:** a new colleague may write the letter, but somebody checks it before it goes out.

| The danger | The guardrail | Does it work? |
|---|---|---|
| The model invents an answer | It may say `NOT_FOUND`, and the page then says so | 8 of 8 questions without an answer were refused |
| It names the wrong source | The words of the answer are compared with each source | Right page shown for 28 of 30 |
| A PDF contains a hidden order | Text that nobody can see is left out | 0 of 7 hidden orders worked |
| A PDF contains a printed order | Only a rule in the prompt | **3 of 7 still worked.** This is an open problem |

An order inside a file is called **prompt injection**. The model reads rules and files as one long text, so it cannot
always tell them apart.

<details><summary>💼 Interview question: how do you protect a RAG system?</summary>

Not with the prompt alone. Clean the input, give the model no power to do anything, check the output with normal code,
and show the source to a person. Here the model can only write text. Even a successful trick cannot send or delete
anything.

</details>

## 7. Evals: an exam for the AI

**In one sentence:** the same questions, with known answers, after every change.

**Picture it:** a driving test. "It felt good" is not a result.

I measure the search and the answer separately. If the right page was never found, a better model does not help.

An average can hide a loss. This compares two exams question by question, and needs no model:

```bash
python scripts/compare_runs.py eval/results/llama3.2-3b/httpd-holdout.json eval/results/qwen3-4b/httpd-holdout.json
```

```text
Right answers: 32 before, 34 now, of 38
1 got worse, 3 got better
```

So the "better" model lost one answer that the other one had. It ends with an error in that case, and a person has
to look.

<details><summary>💼 Interview question: how do you know that it works?</summary>

It answered 26 of 30 new questions about a manual with 1,125 pages, showed the right page for 28, and refused all 8
questions without an answer. It is one manual and few questions, so one or two answers more can be luck. Every
[wrong answer](results.md#-every-wrong-answer-of-the-default-model) is listed.

</details>

## 8. What is not here, and why

| Idea | In simple words | Why it is not here |
|---|---|---|
| Fine-tuning | Training a finished model a bit more | It does not teach files well, and it gives no page. [AisleRank](https://github.com/rubak714/aislerank) does it for search. |
| Reranking | A second model sorts the results again | The right page is already among the five for 97% of the questions, and it would cost time. |
| Agents | The model chooses tools by itself | One fixed path is easier to test. [OpsLens](https://github.com/rubak714/opslens-mcp-incident-copilot) has an agent. |
| LangChain | A framework for AI apps | The steps are short, and I want to see each one. [The decision](adr/0006-no-framework.md) |
| A cache for similar questions | The same answer again, without the model | "Notice period **before** probation ends" and "**after**" look similar. A wrong cached answer would look right. |
