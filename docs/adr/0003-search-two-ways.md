# 3. Search by meaning and by keyword, then merge

**The question:** which search finds the right page?

**Decision:** both. Chroma ranks by meaning, SQLite ranks by words, and the two rankings are merged by
position only (reciprocal rank fusion).

**Why:** they fail in different places. "How long may I stay away without a doctor?" shares no word with
"a certificate is needed from day four". And "E24" has no meaning, it is only a name. On the
[new questions](../results.md) the merged ranking put the right page first in 77% of the cases, meaning
alone in 70% and keywords alone in 53%.

The positions are merged and not the scores, because a distance between vectors and a keyword score have
no common scale.

**The price:** the text is stored twice, and both stores must be kept in step.

**Other ways:** a second model that sorts the candidates again. It could help, but it would make a slow
computer slower, and in 97% of the new questions the right page is already among the five.
