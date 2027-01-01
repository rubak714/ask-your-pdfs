# ✍️ My decisions

Code can be written by an AI assistant. Somebody still has to choose, and say why. This page is for that.

> [!IMPORTANT]
> Claude prepared the questions and the numbers. **Only I fill in "My choice" and "My reason".** As long as it
> says "open", the program uses a setting that Claude picked. When I choose something else, the code changes, and the
> commit is linked here.

## 1. Which model should answer?

| | Right answers | Right page | Says no correctly | Time |
|---|---|---|---|---|
| Qwen3 4B, used today | 26 of 30 | 28 of 30 | 8 of 8 | 22 s |
| Llama 3.2 3B | 24 of 30 | 27 of 30 | 8 of 8 | 15 s |

**The question behind it:** is a small, uncertain gain worth 7 more seconds for every question?

- **My choice:** open
- **My reason:** open
- **Date:** open

## 2. Which search model should be the normal one?

| | English, new questions | German questions |
|---|---|---|
| nomic-embed-text, used today | 97% | 53% |
| embeddinggemma | 97% | 83% |

**The question behind it:** who uses this in Germany, and in which language do they ask?

- **My choice:** open
- **My reason:** open
- **Date:** open

## 3. What should happen when a PDF gives orders?

Printed orders worked in [3 of 7 tries](results.md#%EF%B8%8F-what-if-a-pdf-gives-orders).

| Way | Good | Bad |
|---|---|---|
| Only show the source, as today | nothing is blocked by mistake | a person can miss the trick |
| Warn when a page contains words like "ignore the rules" | the person looks twice | wrong alarms, and new tricks get through |
| Refuse such a page | the safest way | a real document about AI safety would be refused too |

- **My choice:** open
- **My reason:** open
- **Date:** open

The numbers come from the [results page](results.md). The older decisions, with their price, are in
[`adr/`](adr).
