# 🚧 Known limits

## What it gets wrong

- **Small models make mistakes.** About one in eight new questions had no right answer. That is why the
  page is shown.
- **A document can give orders to the model.** Three of seven hidden texts got their word into the answer.
  The right amount stayed in the answer each time, but one false "correction" made the model say that it
  found nothing. All answers are in the [results](results.md). An answer is shown as plain text, so a
  hidden order cannot open a link or run anything.
- **A question about the whole file does not work.** "Summarise this contract" or "how often is X
  mentioned" would need every page, and the model gets five excerpts.
- **It has no memory.** Every question stands alone, "and after that?" does not work.

## What it reads badly

- Tables and pages with several columns can come out of a PDF in a confusing order.
- Pictures and charts are not described. OCR runs only on pages without a text layer, so text inside a
  picture on a normal page is missed.
- OCR was tested with one clean printed scan. Handwriting and other alphabets were not tested.
- A sentence that runs over a page break is cut in two.
- The yellow mark ends at a full stop. A heading without one is marked together with the sentence after it.
- German questions need [another embedding model](../README.md#-and-in-german), and the answer may still come in
  English.

## What the numbers do not show

- One English manual and 60 answerable questions are a small test. Results move by a question or two.
- Claude wrote the questions after reading the pages. Real people ask in stranger ways.
- An answer counts as right if it contains the expected words. "Set it to none" counted as wrong, because
  `AllowOverride None` was expected.
- All times come from one cloud computer with 4 CPU cores and no graphics card.
- The models came from Docker Hub, because ollama.com could not be reached from there. The command
  `ollama pull` itself was not tested.

## What is missing for a team

| Missing | Why it matters | A first step |
|---|---|---|
| Accounts | whoever reaches the page can read every file | a login, before it listens on more than this computer |
| Rights per file | not everybody may read every contract | filter by person before the search, never after it |
| An encrypted index | `.askpdf` holds the text of all files | an encrypted disk |
| Many people at once | one answer keeps 4 cores busy for 20 seconds | a graphics card, and a queue |
