"""Project 13: a question-answering assistant for the RB-7 robot manual, with search and evaluation (Tasks 1 to 10).

Fill in each function or method. Delete the `raise NotImplementedError(...)` line and write
your code in its place. Check your work from the projects folder with:

    python3 check.py p13

You build a complete retrieval-augmented generation (RAG) system:

- prompts and structured output
- chunking
- keyword search (BM25)
- vector search
- hybrid fusion
- answering with citations
- an evaluation harness that measures retrieval and answers, including when the system should say
  "I don't know"

The "language model" is robolib.docs.OfflineReader, a predictable stand-in that answers only from the
sources in its prompt. Every function here works the same way with a real LLM: any function that takes a
prompt string and returns a reply string can be passed as `llm`.
Only the standard library is used. Each docstring says exactly what to return, with an example.
"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib.docs import IDK  # noqa: E402

STOP = set("a an the of to in on for and or is are be by at it its this that with as from what which how do "
           "does i my can when should".split())


def tokenize(text):
    """Lower-case words and numbers (keeping 1.5, e05 and wi-fi whole), minus very common words (provided)."""
    return [w for w in re.findall(r"[a-z0-9]+(?:[.\-][a-z0-9]+)*", text.lower()) if w not in STOP]


# ---------------------------------------------------------------- lesson 1: prompts and structured output

def build_prompt(question, chunks):
    """Task 1 (lesson 1). The prompt sent to the language model.

    chunks is a list of dicts with a "text" key. Return one string made of these lines, joined by "\\n":
      "Answer the question using only the numbered sources below."
      "Cite the source number in square brackets, like [2]."
      "If the sources do not contain the answer, reply exactly: " + IDK
      ""                                        (an empty line)
      "Sources:"
      "[1] <text of chunks[0]>", "[2] <text of chunks[1]>", ...   (numbered from 1)
      ""
      "Question: <question>"
    With no chunks, the "Sources:" line is followed directly by the empty line.
    """
    raise NotImplementedError("Task 1: build_prompt")


def extract_json(reply, required=()):
    """Task 2 (lesson 1). Pull a JSON object out of a model's reply, or return None.

    Models often wrap JSON in ```json fences or add a sentence before or after it. Find the FIRST "{" and
    the "}" that closes it (count nested braces, and ignore braces inside JSON strings, which start and end
    with a double quote; a backslash escapes the next character). Parse that text with json.loads.
    Return the dict if it parses, is a dict, and has every key in `required`; otherwise return None.
    Examples:
      extract_json('Sure! {"action": "stop"} Done.') == {"action": "stop"}
      extract_json('```json\\n{"a": {"b": 1}}\\n```') == {"a": {"b": 1}}
      extract_json('{"msg": "use } carefully"}') == {"msg": "use } carefully"}
      extract_json('no json here') is None;  extract_json('{"a": 1}', required=["b"]) is None
    """
    raise NotImplementedError("Task 2: extract_json")


# ---------------------------------------------------------------- lesson 2: retrieval

def chunk_text(text, max_words=60, overlap=1):
    """Task 3 (lesson 2). Split text into chunks of whole sentences.

    Sentences end with ".", "!" or "?" followed by whitespace: re.split(r"(?<=[.!?])\\s+", text.strip()).
    Build chunks greedily: start with a sentence, keep adding the next sentence while the chunk's total word
    count (str.split) stays <= max_words. A single sentence longer than max_words is a chunk on its own.
    The next chunk starts `overlap` sentences before the end of the previous one (but always at least one
    sentence later than the previous start). Stop after the chunk that contains the last sentence.
    Return a list of strings (sentences joined by single spaces). Empty text gives [].
    Example: with sentences of 3, 3 and 3 words, max_words=6, overlap=1: chunks are s1+s2, then s2+s3.
    """
    raise NotImplementedError("Task 3: chunk_text")


def make_chunks(sections, max_words=60, overlap=1):
    """Chunks of every manual section: dicts {"id": "battery#0", "section": "battery", "text": ...} (provided)."""
    out = []
    for s in sections:
        for k, t in enumerate(chunk_text(s["text"], max_words, overlap)):
            out.append({"id": "%s#%d" % (s["id"], k), "section": s["id"], "text": t})
    return out


class BM25:
    """Keyword search with the Okapi BM25 score."""

    def __init__(self, texts, k1=1.5, b=0.75):
        """Task 4 (lesson 2), part 1. Index a list of texts.

        Store k1 and b, the tokenized documents self.docs (tokenize each text), self.N (number of documents),
        self.avgdl (mean document length in tokens), self.tf (a list with one {term: count} dict per document)
        and self.df ({term: number of documents that contain it}).
        """
        raise NotImplementedError("Task 4: BM25.__init__")

    def idf(self, term):
        """log(1 + (N - n + 0.5) / (n + 0.5)) where n = df of the term (0 if unseen) (provided)."""
        n = self.df.get(term, 0)
        return math.log(1 + (self.N - n + 0.5) / (n + 0.5))

    def scores(self, query):
        """Task 4 (lesson 2), part 2. One BM25 score per document, in document order.

        For each document d and each query token t (tokenize(query); repeated tokens count each time)
        that occurs in d with count f:
            add idf(t) * f * (k1 + 1) / (f + k1 * (1 - b + b * len(d) / avgdl))
        Documents without any query token score 0.0.
        """
        raise NotImplementedError("Task 4: BM25.scores")


def embed(text, dim=512):
    """Task 5 (lesson 2), part 1. A small "embedding": hashed letter trigrams, normalised to length 1.

    v = [0.0] * dim. For each token w in tokenize(text): g = "#" + w + "#"; for each of its 3-letter
    windows t = g[i:i+3]: h = 0; for each character ch in t: h = (h * 31 + ord(ch)) % 1000003;
    then v[h % dim] += 1. Finally divide v by its length sqrt(sum of squares) (leave all zeros as they are).
    Similar spellings share trigrams, so "batery" lands near "battery". (Real systems use a neural network
    trained so that texts with similar MEANING land close together; the interface is the same.)
    """
    raise NotImplementedError("Task 5: embed")


def cosine(a, b):
    """Task 5 (lesson 2), part 2. Cosine similarity of two vectors: dot / (|a| |b|); 0.0 if either is all zeros."""
    raise NotImplementedError("Task 5: cosine")


# ---------------------------------------------------------------- lesson 3: retrieval-augmented generation

def rrf(rankings, k=60):
    """Task 6 (lesson 3), part 1. Reciprocal rank fusion of several rankings.

    rankings is a list of lists of item ids, best first. Each item gets the sum over rankings of
    1 / (k + position), with position counted from 1. Return all items, highest fused score first;
    break ties by the item itself, smallest first (sort by (-score, item)).
    Example: rrf([["a", "b"], ["b", "c"]], k=0) == ["b", "a", "c"]   (b: 1/2 + 1/1; a: 1/1; c: 1/2)
    """
    raise NotImplementedError("Task 6: rrf")


class Retriever:
    """Searches a list of chunks by keywords, by vectors, or both."""

    def __init__(self, chunks):
        """Index the chunks for both kinds of search (provided)."""
        self.chunks = chunks
        self.bm25 = BM25([c["text"] for c in chunks])
        self.vectors = [embed(c["text"]) for c in chunks]

    def search(self, query, k=3, method="hybrid"):
        """Task 6 (lesson 3), part 2. The k best chunks (the dicts themselves) for the query.

        method "bm25":   rank chunk indices by self.bm25.scores(query), highest first
        method "vector": rank chunk indices by cosine(embed(query), vector), highest first
        method "hybrid": rrf of the two index rankings (k=60 inside rrf)
        Ties keep the lower index first (use a stable sort). Return [self.chunks[i] for the top k].
        """
        raise NotImplementedError("Task 6: Retriever.search")


def answer(question, retriever, llm, k=3, method="hybrid"):
    """Task 7 (lesson 3). Retrieve, prompt, generate, and collect the citations.

    chunks = retriever.search(question, k, method); prompt = build_prompt(question, chunks);
    reply = llm(prompt). Citations are the numbers in square brackets in the reply, such as [2]: map each
    number n (1..len(chunks)) to chunks[n-1]["id"], in order of first appearance, without repeats; ignore
    numbers out of range. Return {"answer": reply, "sources": [cited chunk ids], "retrieved": [ids of all
    retrieved chunks], "prompt": prompt}.
    """
    raise NotImplementedError("Task 7: answer")


# ---------------------------------------------------------------- lesson 4: evaluation

def recall_at_k(retrieved_sections, relevant, k):
    """Task 8 (lesson 4), part 1. 1.0 if any of the first k retrieved sections is relevant, else 0.0.

    retrieved_sections is a list of section ids, best first (it may repeat a section); relevant is a list
    of section ids. If relevant is empty (an unanswerable question), return None.
    """
    raise NotImplementedError("Task 8: recall_at_k")


def reciprocal_rank(retrieved_sections, relevant):
    """Task 8 (lesson 4), part 2. 1 / (position of the first relevant section, counted from 1); 0.0 if none
    is relevant; None if relevant is empty. MRR is the mean of this over questions."""
    raise NotImplementedError("Task 8: reciprocal_rank")


def grade(reply, item):
    """Task 9 (lesson 4). Grade one answer. Return one of "correct", "wrong", "abstained", "hallucinated".

    item is a question dict: {"q", "sections", "answer"}. "Abstaining" means the reply contains
    "don't know" (any letter case).
      answerable question (sections not empty):
        abstained -> "abstained"; every word in item["answer"] found in the reply (case-insensitive)
        -> "correct"; otherwise "wrong"
      unanswerable question (sections empty):
        abstained -> "correct"; anything else -> "hallucinated"
    """
    raise NotImplementedError("Task 9: grade")


def evaluate(questions, retriever, llm, k=3, method="hybrid"):
    """Task 10 (lesson 4). Run the whole system on every question and summarise.

    For each question: res = answer(q["q"], retriever, llm, k, method); g = grade(res["answer"], q);
    sections = the "section" of each retrieved chunk (look them up in retriever.chunks by id), in order;
    r = recall_at_k(sections, q["sections"], k); rr = reciprocal_rank(sections, q["sections"]).
    Return a dict:
      "n": number of questions, "accuracy": fraction graded "correct",
      "counts": {"correct": .., "wrong": .., "abstained": .., "hallucinated": ..} (all four keys),
      "recall": mean of r over answerable questions, "mrr": mean of rr over answerable questions,
      "rows": a list with, per question, {"q", "grade", "answer", "sources"}
    """
    raise NotImplementedError("Task 10: evaluate")
