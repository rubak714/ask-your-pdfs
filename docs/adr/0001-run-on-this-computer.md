# 1. Everything runs on one computer

**The question:** which model reads the files?

**Decision:** a small model in Ollama. An Ollama server on another computer and Ollama's cloud models are
refused with an error.

**Why:** people keep contracts, payslips and medical letters as PDF. A promise like "nothing leaves your
computer" is worth little if one forgotten environment variable breaks it. That is why the program checks
it on every start, instead of only saying it in the README.

**The price:** a model with 4 billion parameters makes mistakes that a big one would not make, and an
answer takes about 20 seconds without a graphics card. Someone with an own GPU server at home cannot use
it without changing [`models.py`](../../askpdf/models.py).

**Other ways:** a cloud API is faster and better, and needs a key, money and trust.
