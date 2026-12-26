# 1. The right answer with the wrong page

**What it looked like:** a correct answer, followed by a tidy `[3]`. The fact was in excerpt 1.

**Why it matters:** the page is the reason why this tool exists. A reader who opens the wrong page finds
nothing there, and then doubts a correct answer.

**The cause:** the small model copies the fact correctly and mixes up the number.

**The fix:** the citation is compared with all five excerpts and moves to the one that clearly fits better.
See [decision 4](../adr/0004-check-every-citation.md).

**How it stays fixed:** tests in [`test_answer.py`](../../tests/test_answer.py) with a citation that is
wrong, one that does not exist, and one that is right and must not move.

**The lesson:** a source that nobody checks is decoration.
