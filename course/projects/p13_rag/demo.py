"""Project 13 demo: evaluate YOUR retrieval-augmented assistant on the RB-7 manual.

Run it from the projects folder:
    python3 p13_rag/demo.py                      uses YOUR code
    python3 p13_rag/demo.py --solution           uses the reference solution
    python3 p13_rag/demo.py --ask "how do I clean the lidar?"     ask one question
Add --open to open the report in your browser automatically.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                                    # noqa: E402
from robolib.plot import Figure, save_html                          # noqa: E402
from robolib.docs import MANUAL, QUESTIONS, OfflineReader, IDK      # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"

MESSY_REPLIES = [
    '{"action": "go_to", "target": "dock 2"}',
    'Sure! Here is the command:\n```json\n{"action": "pick_up", "target": "red box"}\n```',
    'I will do that. {"action": "stop", "target": null} Let me know if you need more.',
    '{"action": "say", "target": "Mind the {gap}"}',
    "{'action': 'go_to', 'target': 'shelf 3'}",
    'The robot should go to shelf 3.',
    '{"action": "go_to"}',
    '{"action": "turn", "target": "left"',
]


def main():
    import rag as R
    OUT.mkdir(exist_ok=True)
    chunks = R.make_chunks(MANUAL, max_words=60, overlap=1)                      # Task 3
    retriever = R.Retriever(chunks)                                               # Tasks 4-5
    reader = OfflineReader()

    if "--ask" in sys.argv:
        q = sys.argv[sys.argv.index("--ask") + 1]
        res = R.answer(q, retriever, reader)                                     # Tasks 1, 6, 7
        print("Q:", q)
        print("A:", res["answer"])
        print("Sources:", ", ".join(res["sources"]) or "none", "| retrieved:", ", ".join(res["retrieved"]))
        return

    results = {}
    for m in ("bm25", "vector", "hybrid"):
        results[m] = R.evaluate(QUESTIONS, retriever, reader, k=3, method=m)      # Tasks 8-10
    words = lambda p: len(p.split())
    prompt_words = {m: sum(words(R.answer(q["q"], retriever, reader, 3, m)["prompt"]) for q in QUESTIONS[:10]) / 10
                    for m in ("bm25", "vector", "hybrid")}

    nothing = R.evaluate(QUESTIONS, R.Retriever(chunks), lambda p: reader(R.build_prompt(p.split("Question: ")[-1], [])))

    class Everything:
        def __init__(self):
            self.chunks = chunks

        def search(self, q, k=3, method=None):
            return chunks
    everything = R.evaluate(QUESTIONS, Everything(), reader, k=len(chunks))
    all_words = words(R.build_prompt("x", chunks))

    # accuracy against k
    ks = [1, 2, 3, 4, 6, 8]
    f = Figure("Answer accuracy against the number of retrieved chunks k", "k (chunks in the prompt)", "accuracy", height=320)
    for m, colr in (("bm25", "#7d756c"), ("vector", "#2f6fdf"), ("hybrid", "#ff5a1f")):
        f.line(ks, [R.evaluate(QUESTIONS, retriever, reader, k=k, method=m)["accuracy"] for k in ks], label=m, color=colr)
    figs = [f]

    typo = [q for q in QUESTIONS if q.get("kind") == "typo"]
    typo_recall = {m: sum(R.recall_at_k([c["section"] for c in retriever.search(q["q"], 3, m)], q["sections"], 3)
                          for q in typo) for m in results}
    hall = [r for r in results["hybrid"]["rows"] if r["grade"] == "hallucinated"]
    misses = {m: [r["q"] for r in results[m]["rows"] if r["grade"] not in ("correct",)] for m in results}

    parsed = [R.extract_json(r, required=["action", "target"]) for r in MESSY_REPLIES]          # Task 2
    table = [["System", "Recall@3", "MRR", "Correct", "Wrong", "Abstained", "Hallucinated", "Prompt words"]]
    for name, ev, pw in [("No retrieval", nothing, words(R.build_prompt("x", []))),
                         ("BM25 (keywords)", results["bm25"], prompt_words["bm25"]),
                         ("Vector (trigrams)", results["vector"], prompt_words["vector"]),
                         ("Hybrid (RRF)", results["hybrid"], prompt_words["hybrid"]),
                         ("Whole manual in the prompt", everything, all_words)]:
        c = ev["counts"]
        rec = "-" if name in ("No retrieval", "Whole manual in the prompt") else "%.2f" % ev["recall"]
        mrr = "-" if rec == "-" else "%.2f" % ev["mrr"]
        table.append([name, rec, mrr, "%d / %d" % (c["correct"], ev["n"]), str(c["wrong"]), str(c["abstained"]),
                      str(c["hallucinated"]), "-" if pw is None else "%d" % round(pw)])

    ex = R.answer("How should the battery be stored for more than a month?", retriever, reader)
    notes = ["Computed with rag.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
             "Knowledge base: the RB-7 manual, %d sections cut into %d chunks of at most 60 words. Test set: %d "
             "questions with known answers, including %d typed with typos and %d that the manual cannot answer."
             % (len(MANUAL), len(chunks), len(QUESTIONS), len(typo), sum(1 for q in QUESTIONS if not q["sections"])),
             "Example: 'How should the battery be stored for more than a month?' -> %s  (cited: %s)"
             % (ex["answer"], ", ".join(ex["sources"])),
             "Typo questions with the right section in the top 3: BM25 %d of %d, vector %d of %d, hybrid %d of %d. "
             "Keywords need exact spellings; letter trigrams forgive typos."
             % (typo_recall["bm25"], len(typo), typo_recall["vector"], len(typo), typo_recall["hybrid"], len(typo)),
             "Not answered correctly. BM25: [%s]  Vector: [%s]  Hybrid: [%s]  Fusion keeps exact matches on codes "
             "such as E05 and the typo tolerance of vectors."
             % (" / ".join(misses["bm25"]) or "none", " / ".join(misses["vector"]) or "none", " / ".join(misses["hybrid"]) or "none"),
             "Hallucination check: %s" % ("; ".join("'%s' was answered with '%s' although the manual does not say."
                                                   % (r["q"], r["answer"]) for r in hall) or "none."),
             "The whole manual fits in one prompt of %d words, so here 'stuff everything in' also works, at about "
             "%d times the prompt length (and cost) per question. Retrieval matters when the documents are far "
             "larger than the context window, or when every token is paid for." % (all_words, round(all_words / prompt_words["hybrid"])),
             "Structured output: extract_json recovered a valid {action, target} object from %d of %d messy model "
             "replies (fenced, with chatter, with braces inside strings); it correctly refused the %d with single "
             "quotes, no JSON, a missing key or a missing brace."
             % (sum(p is not None for p in parsed), len(parsed), sum(p is None for p in parsed))]
    path = save_html(OUT / "rag_report.html", figs, title="A retrieval-augmented assistant for the RB-7 manual",
                     notes=notes, table=table, open_browser="--open" in sys.argv)
    for row in table:
        print("  %-28s %-9s %-6s %-9s %-6s %-10s %-13s %s" % tuple(row))
    print("Report written to:", path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p13' to see progress, or add --solution to see the finished report.")
