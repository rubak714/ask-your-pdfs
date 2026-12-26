# 5. Do the slow work first, change the index last

**The question:** what is left when somebody closes the laptop in the middle of a long file?

**Decision:** all chunks of a file are embedded before anything is written. The old version is removed only
then, and the row that says "this file is done" comes last.

**Why:** the first version removed the old text first. If the new version then failed, both were gone.
[The whole story](../incident-reports/03-the-interrupted-file.md)

**The price:** all embeddings of one file wait in memory, and an interrupted file starts again from its
beginning. For 1,125 pages that is about a quarter of an hour of work.

**Other ways:** save after every page. That needs a second kind of "done", and one more thing to test.
