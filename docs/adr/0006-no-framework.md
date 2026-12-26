# 6. No framework around it

**The question:** LangChain and LlamaIndex can do most of this. Why not use one?

**Decision:** plain Python, with one library for each job that is really hard: PDF, OCR, vectors, web server.

**Why:** the interesting parts are the merge, the citation check and the prompt. Here each of them is a
function of a few lines that can be read, tested and changed. The whole package is about 1,000 lines.

**The price:** a new file type or another vector database has to be written by hand.

**Other ways:** a framework is the better choice for many sources and many models. This tool has one of each.
