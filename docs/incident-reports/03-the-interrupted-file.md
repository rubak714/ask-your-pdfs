# 3. Two ways to lose a file

**What it looked like:** nothing. That was the problem.

**The first way:** a file has changed, so it is indexed again. The old text was removed first. When Ollama
then stopped, the old version was gone and the new one was not there.

**The second way:** the run was interrupted in the middle of a long file. The vectors of the first half stayed in Chroma,
but no list knew them. They took places in the search results and led to nothing.

**The fix:** first embed the whole file, then change the index. See
[decision 5](../adr/0005-embed-first-write-last.md).

**How it stays fixed:** a test lets Ollama fail in the middle of a file and then asks a question about the
old version.

**The lesson:** "remove the old, add the new" has a gap in the middle. Somebody will fall into it.
