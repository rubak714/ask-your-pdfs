# 2. A chunk has exactly one page

**The question:** where may the text be cut?

**Decision:** at sentences and lines, after at most 900 characters, and always at the end of a page.

**Why:** the page number is the promise of this project. A chunk that runs from page 11 to page 12 has two
possible pages, and one of them is wrong.

**The price:** a sentence that runs over a page break is cut in two, and neither half may be enough to
answer a question.

**Other ways:** store a range such as "11 to 12". Then the reader has to search again, and that is the work
this tool should save.
