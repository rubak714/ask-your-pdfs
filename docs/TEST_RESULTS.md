# 🧪 Test results

## What was run, and where

| Check | Where | Result |
|---|---|---|
| Automatic tests | GitHub, Linux and Windows, Python 3.11 and 3.13 | [the latest runs](https://github.com/rubak714/ask-your-pdfs/actions) |
| Exam with 76 answerable and unanswerable questions, two chat models | cloud Linux computer, 4 CPU cores, no graphics card | [results](results.md) |
| German questions, two embedding models | same computer | [results](results.md#-what-happens-with-german-questions) |
| Orders in a PDF, hidden and printed | same computer | [results](results.md#%EF%B8%8F-what-if-a-pdf-gives-orders) |
| Web page, light and dark, wide and narrow | Chrome on the same computer | screenshots in the [README](../README.md) |

**Not tested:** `ollama pull`, because ollama.com could not be reached from the cloud computer. The same
models came from Docker Hub. Also not tested: a Mac, a graphics card, and Windows together with a real
model. My own runs are in the [learning journal](LEARNING_JOURNAL.md).

## Repeat it

```bash
python scripts/get_eval_corpus.py                 # 4 MB from archive.apache.org
export ASKPDF_INDEX_DIR=.askpdf/httpd             # keep it apart from your own files
askpdf index eval/corpus                          # about a quarter of an hour on 4 CPU cores
askpdf eval eval/httpd-holdout.jsonl              # search only, a few seconds
askpdf eval eval/httpd-holdout.jsonl --answers    # about 15 minutes on 4 CPU cores
python scripts/try_ligatures.py                   # needs no model
python scripts/try_injections.py                  # about 5 minutes
```

Numbers move by a question or two between computers. The script
[`report.py`](../scripts/report.py) turns the stored results into the tables, the picture and the numbers
in the README, and a test fails if they do not match.

## Which test guards what

| Promise | Test |
|---|---|
| The page number is right | [`test_index.py`](../tests/test_index.py), [`test_answer.py`](../tests/test_answer.py) |
| A scan is read and marked | [`test_text.py`](../tests/test_text.py), [`test_highlight.py`](../tests/test_highlight.py) |
| No file is lost or doubled | [`test_index.py`](../tests/test_index.py) |
| Nothing leaves the computer | [`test_models.py`](../tests/test_models.py) |
| The commands explain what to do | [`test_cli.py`](../tests/test_cli.py) |
| The documents tell the truth | [`test_docs.py`](../tests/test_docs.py) |
