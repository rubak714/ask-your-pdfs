# 2. The last page does not exist

**What it looked like:** a file with a blank page in it. The answer cites page 3, and the web page says
"No such page".

**The cause:** blank pages were left out, so three pages were counted as two. The picture of page 3 was
refused, because the file seemed to end at page 2.

**The fix:** a blank page is a page without text, and it still counts.

**How it was found:** not by a user. The question was "which page would this code get wrong?", and then a
test with a blank page in the middle. It failed at once.

**How it stays fixed:** the test is in [`tests/`](../../tests).

**The lesson:** a sample file is polite. It has no blank pages, no copies and no broken numbering.
