# Project 13: A manual assistant with retrieval and evaluation

Warehouse staff ask the same questions every day. What does error E05 mean? How fast may the rover drive near people? How do I clean the lidar? In this project you build `rag.py`, an assistant that answers from the operator manual of the RB-7 warehouse rover and cites its sources. You also build the evaluation harness that proves how well it works. This is retrieval-augmented generation (RAG), the most common way companies put language models to work on their own documents. You write every part:

- a prompt template
- a parser for structured output
- sentence-based chunking
- keyword search (BM25)
- vector search
- hybrid fusion
- answering with citations
- metrics for retrieval and for answers, including whether the system knows when to say "I don't know"

The "language model" is `robolib.docs.OfflineReader`, a predictable stand-in that answers only from the numbered sources in its prompt. That keeps the project fully offline, and it makes the evaluation a fair test of your retrieval. Every function also works with a real LLM: anything that takes a prompt string and returns a reply string can be passed as `llm`.

**File you edit:** `rag.py` (Tasks 1–10).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/docs.py`. That file holds the manual (24 sections), 42 labelled test questions and the offline reader.

## How to work

1. In the app, open this project's workspace and press **Run tests**. On a laptop, run `python3 check.py p13` from the `projects` folder. Every task fails at first. That is expected.
2. Work through the tasks in order. Replace each `raise NotImplementedError(...)` line with your code and run the tests again.
3. Try it by hand as you go: `python3 p13_rag/demo.py --ask "what does E07 mean?"` prints the answer, the cited chunk and the retrieved chunks. Add `--solution` to compare with the reference.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `build_prompt`: instructions, numbered sources and the question |
| 2 | 1 | `extract_json`: find and parse the first JSON object in a messy model reply |
| 3 | 2 | `chunk_text`: whole-sentence chunks with overlap |
| 4 | 2 | `BM25`: index the chunks and score a query |
| 5 | 2 | `embed` (hashed letter trigrams) and `cosine` |
| 6 | 3 | `rrf` (reciprocal rank fusion) and `Retriever.search` with bm25, vector or hybrid |
| 7 | 3 | `answer`: retrieve, prompt, call the model, collect the cited chunk ids |
| 8 | 4 | `recall_at_k` and `reciprocal_rank` |
| 9 | 4 | `grade`: correct, wrong, abstained or hallucinated |
| 10 | 4 | `evaluate`: run the system on the test set and summarise |

## The demo

When all ten tasks pass, run:

```console
python3 p13_rag/demo.py --open
```

In the app, press **Run demo** in the workspace. It takes about a second. The report `p13_rag/out/rag_report.html` compares five systems on 42 questions. Seven of the questions are typed with typos, as real users type, and five cannot be answered from the manual. Results with the reference solution:

| System | Recall@3 | MRR | Correct | Hallucinated | Prompt words |
|---|---|---|---|---|---|
| No retrieval | – | – | 5 / 42 | 0 | 39 |
| BM25 (keywords) | 0.97 | 0.94 | 40 / 42 | 1 | 193 |
| Vector (letter trigrams) | 1.00 | 0.96 | 40 / 42 | 1 | 200 |
| Hybrid (reciprocal rank fusion) | 1.00 | 0.99 | 41 / 42 | 1 | 200 |
| Whole manual in the prompt | – | – | 41 / 42 | 1 | 1,605 |

What the numbers show:

- **The two kinds of search fail differently.** BM25 needs exact words, so it misses "when shuold the wheel treds be replaced". The trigram vectors forgive typos, but they blur "E05" into "E01". Fusion keeps the strengths of both.
- **One hallucination survives every system.** Asked "How many rovers can one fleet server control?", the system answers with a sentence about the fleet server that does not answer the question. The evaluation catches it, and you would only notice it by testing questions the documents cannot answer.
- **"Put the whole manual in the prompt" works too, at 8 times the prompt length.** This manual is tiny. Retrieval earns its place when the documents are far larger than the context window, and when every token costs money.

The report also plots accuracy against the number of retrieved chunks *k*. It tests `extract_json` on eight messy model replies: four are recovered and four are rightly refused.

## Stretch goals

- **Plug in a real model.** On a laptop with an API key, write `llm(prompt)` that calls a hosted model and returns its text, then run `evaluate` with it. Compare accuracy, abstentions and hallucinations with the offline reader. Do not send private documents to an API without permission.
- **Contextual chunks.** Prefix every chunk with its section title ("Battery: ..."). Does retrieval improve?
- **Chunk size sweep.** Try `max_words` of 25, 40, 60 and 100. Plot accuracy and prompt size.
- **Fix the hallucination.** Raise the reader's `min_overlap`, or add a rule in `answer` that refuses when the best retrieval score is low. What does it cost in abstentions on answerable questions?
- **A harder test set.** Write 15 new questions with synonyms ("How heavy" instead of "weigh"). Which method suffers most? This is where neural embeddings beat letter trigrams.
- **Re-ranking.** Retrieve 10 chunks with hybrid search, re-score them with a slower, more careful function, and keep the best 3.

## Portfolio angle

Most RAG demos stop at "it answered my question". Yours measures recall, MRR, accuracy, abstention and hallucination on a labelled test set, and compares methods honestly. Put `rag.py`, the report and a short write-up on GitHub. A fair résumé line: "Built and evaluated a retrieval-augmented QA system from scratch (BM25, vector search, reciprocal rank fusion, citations): 98% accuracy on a 42-question test set including typos and unanswerable questions. Analysed failure modes, including one hallucination that every retrieval method missed."
