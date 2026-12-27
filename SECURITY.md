# 🔒 Security

This tool reads private files, so this page says what protects them and what does not.

| Danger | Protection | Tested |
|---|---|---|
| The text goes to another computer | an Ollama server elsewhere and cloud models are refused, and Chroma's usage reports are off | [`test_models.py`](tests/test_models.py) |
| Somebody in the same Wi-Fi opens the page | the server listens only on `127.0.0.1`, and there is no setting for more | by reading the code |
| A web page in another tab asks the local server | requests with a foreign host name are refused, so a domain that points to `127.0.0.1` gets nothing | [`test_answer.py`](tests/test_answer.py) |
| A file name or an answer contains HTML | everything is inserted as text, never as HTML | by reading the code |
| The page asks for any file on the disk | it can only name a place in the list of indexed files | [`test_answer.py`](tests/test_answer.py) |
| A PDF hides orders to the model in invisible text | such text is left out, and `askpdf index` prints it as a warning | [`test_hidden.py`](tests/test_hidden.py) |
| A PDF gives orders in normal text | only partly: the prompt says to ignore them, and [three of seven got through](docs/results.md) | [`try_injections.py`](scripts/try_injections.py) |

**Not protected:** the folder `.askpdf` holds the text of your files without encryption. Treat it like the
files, and do not commit it. `.gitignore` leaves it out.

**Not under control:** Ollama is a program of its own. It may contact ollama.com, for example for updates.

Did you find a problem? Please open an issue without private data in it.
