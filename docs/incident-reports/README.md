# 🏛️ Incident reports

Real defects of this project. All of them are fixed, and each one has a test or a measurement.

| | Report | It looked like | It was |
|---|---|---|---|
| 1 | [The wrong page](01-the-wrong-page.md) | a correct answer with a source | the number of another source |
| 2 | [The missing last page](02-the-missing-last-page.md) | a deleted page | a blank page that nobody had counted |
| 3 | [The interrupted file](03-the-interrupted-file.md) | nothing at all | an old version thrown away too early |
| 4 | [The flattering exam](04-the-flattering-exam.md) | a clear winner | questions the tool had already practised with |

**Three smaller ones**

| Defect | What changed |
|---|---|
| The same PDF in two folders filled the five places with the same page twice | copies are found by their content and left out |
| Two files that swapped names were both lost | the content decides which file it is, not the name |
| With `OLLAMA_HOST` or a `cloud` model, the text of the files would have left the computer without a word | both are refused with an explanation |
