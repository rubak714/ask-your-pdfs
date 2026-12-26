# 4. The exam that was too kind

**What it looked like:** on the first 30 questions Qwen3 4B gave 27 right answers and Llama 3.2 3B gave 21.
A clear winner.

**The doubt:** the same 30 questions had been used to improve the prompt and the citation check. The tool
had seen the exam before.

**The test:** 38 new questions, committed in [`c96b77e`](https://github.com/rubak714/ask-your-pdfs/commit/c96b77e)
before the default model was changed, and asked once per model.

| | First questions | New questions |
|---|---|---|
| Qwen3 4B | 27 of 30 | 26 of 30 |
| Llama 3.2 3B | 21 of 30 | 24 of 30 |

**What it means:** the lead of six became a lead of two, and two can be luck. Qwen3 is still the default,
but for another reason: when it did not know, it said so more often instead of inventing something.

**The lesson:** keep some questions in a drawer. Once they have helped to decide something, they are used up.
