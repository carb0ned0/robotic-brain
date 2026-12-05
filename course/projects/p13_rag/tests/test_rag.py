"""Tests for Project 13. Run them with:  python3 check.py p13"""
import math
import unittest

import rag as R
from robolib.docs import MANUAL, QUESTIONS, OfflineReader, IDK


def chunk(i, text, section=None):
    return {"id": "c%d" % i, "section": section or "s%d" % i, "text": text}


class Task01_Prompt(unittest.TestCase):
    """Task 1 - build_prompt (lesson 1)"""

    def test_exact_layout(self):
        p = R.build_prompt("How fast?", [chunk(0, "Top speed is 1.5 m/s."), chunk(1, "Aisles: 0.8 m/s.")])
        lines = p.split("\n")
        self.assertEqual(lines[0], "Answer the question using only the numbered sources below.")
        self.assertEqual(lines[1], "Cite the source number in square brackets, like [2].")
        self.assertEqual(lines[2], "If the sources do not contain the answer, reply exactly: " + IDK)
        self.assertEqual(lines[3:], ["", "Sources:", "[1] Top speed is 1.5 m/s.", "[2] Aisles: 0.8 m/s.", "",
                                     "Question: How fast?"])

    def test_no_chunks(self):
        p = R.build_prompt("Anything?", [])
        self.assertTrue(p.endswith("Sources:\n\nQuestion: Anything?"))

    def test_works_with_the_reader(self):
        p = R.build_prompt("What is the maximum payload?", [chunk(0, "The maximum payload is 120 kg.")])
        self.assertIn("120", OfflineReader()(p))


class Task02_Json(unittest.TestCase):
    """Task 2 - extract_json (lesson 1)"""

    def test_examples(self):
        self.assertEqual(R.extract_json('Sure! {"action": "stop"} Done.'), {"action": "stop"})
        self.assertEqual(R.extract_json('```json\n{"a": {"b": 1}}\n```'), {"a": {"b": 1}})
        self.assertEqual(R.extract_json('{"msg": "use } carefully"}'), {"msg": "use } carefully"})
        self.assertIsNone(R.extract_json("no json here"))

    def test_required_and_invalid(self):
        self.assertIsNone(R.extract_json('{"a": 1}', required=["b"]))
        self.assertEqual(R.extract_json('{"a": 1, "b": 2}', required=["a", "b"]), {"a": 1, "b": 2})
        self.assertIsNone(R.extract_json("{'single': 'quotes'}"))
        self.assertIsNone(R.extract_json('{"unfinished": 1'))

    def test_escaped_quotes_and_first_object(self):
        self.assertEqual(R.extract_json(r'{"say": "a \"quoted } brace\""} then {"x": 2}'), {"say": 'a "quoted } brace"'})
        self.assertEqual(R.extract_json('first {"x": 1} second {"y": 2}'), {"x": 1})


class Task03_Chunks(unittest.TestCase):
    """Task 3 - chunk_text (lesson 2)"""

    def test_docstring_example(self):
        self.assertEqual(R.chunk_text("A b c. D e f. G h i.", 6, 1), ["A b c. D e f.", "D e f. G h i."])

    def test_no_overlap_and_fit(self):
        self.assertEqual(R.chunk_text("A b c. D e f. G h i.", 6, 0), ["A b c. D e f.", "G h i."])
        self.assertEqual(R.chunk_text("A b c. D e f. G h i.", 100, 1), ["A b c. D e f. G h i."])
        self.assertEqual(R.chunk_text("", 10), [])

    def test_long_sentence_alone_and_progress(self):
        text = "One two three four five six seven. Short one. Another short."
        out = R.chunk_text(text, 4, 1)
        self.assertEqual(out[0], "One two three four five six seven.")
        self.assertEqual(out[-1], "Short one. Another short.")
        out = R.chunk_text("A b c d. E f g h. I j k l.", 4, 3)       # overlap larger than a chunk must still move on
        self.assertEqual(out, ["A b c d.", "E f g h.", "I j k l."])

    def test_manual_chunks(self):
        for s in MANUAL:
            for c in R.chunk_text(s["text"], 60, 1):
                self.assertTrue(c.endswith((".", "!", "?")))
                self.assertIn(c, s["text"])


class Task04_BM25(unittest.TestCase):
    """Task 4 - BM25 (lesson 2)"""

    def setUp(self):
        self.texts = ["the battery charges in 90 minutes", "speed in aisles is 0.8 m/s",
                      "battery battery battery capacity", "clean the lidar window"]
        self.bm = R.BM25(self.texts)

    def test_index(self):
        self.assertEqual(self.bm.N, 4)
        self.assertEqual(self.bm.df["battery"], 2)
        self.assertEqual(self.bm.tf[2]["battery"], 3)
        self.assertAlmostEqual(self.bm.avgdl, sum(len(R.tokenize(t)) for t in self.texts) / 4)

    def test_scores_by_formula(self):
        s = self.bm.scores("battery speed")
        d = R.tokenize(self.texts[0])
        idf = math.log(1 + (4 - 2 + 0.5) / (2 + 0.5))
        expect = idf * 1 * 2.5 / (1 + 1.5 * (1 - 0.75 + 0.75 * len(d) / self.bm.avgdl))
        self.assertAlmostEqual(s[0], expect, places=9)
        self.assertEqual(s[3], 0.0)
        self.assertGreater(s[1], 0)

    def test_ranking_and_saturation(self):
        s = self.bm.scores("battery")
        self.assertGreater(s[2], s[0], "more occurrences score higher")
        self.assertLess(s[2], 3 * s[0], "but BM25 saturates: three times the count is not three times the score")
        self.assertEqual(self.bm.scores("unicorn"), [0.0] * 4)


class Task05_Embed(unittest.TestCase):
    """Task 5 - embed and cosine (lesson 2)"""

    def test_unit_length_and_dim(self):
        v = R.embed("battery charging", dim=64)
        self.assertEqual(len(v), 64)
        self.assertAlmostEqual(sum(x * x for x in v), 1.0, places=9)
        self.assertEqual(R.embed("the of", dim=8), [0.0] * 8)

    def test_exact_hash(self):
        v = R.embed("ab", dim=1000)
        # tokens: "ab" -> "#ab#" -> trigrams "#ab", "ab#"
        def h(t):
            x = 0
            for ch in t:
                x = (x * 31 + ord(ch)) % 1000003
            return x % 1000
        idx = sorted({h("#ab"), h("ab#")})
        self.assertEqual([i for i, x in enumerate(v) if x], idx)

    def test_cosine_and_typos(self):
        self.assertAlmostEqual(R.cosine([1, 0], [0, 2]), 0.0)
        self.assertAlmostEqual(R.cosine([1, 1], [2, 2]), 1.0)
        self.assertEqual(R.cosine([0, 0], [1, 2]), 0.0)
        near = R.cosine(R.embed("batery temprature"), R.embed("battery temperature"))
        far = R.cosine(R.embed("batery temprature"), R.embed("wheel treads"))
        self.assertGreater(near, 0.5)
        self.assertLess(far, 0.2)


class Task06_Search(unittest.TestCase):
    """Task 6 - rrf and Retriever.search (lesson 3)"""

    def test_rrf(self):
        self.assertEqual(R.rrf([["a", "b"], ["b", "c"]], k=0), ["b", "a", "c"])
        self.assertEqual(R.rrf([[2, 0, 1], [0, 2, 1]], k=60), [0, 2, 1])
        self.assertEqual(R.rrf([]), [])

    def test_methods(self):
        ret = R.Retriever(R.make_chunks(MANUAL, 60, 1))
        self.assertEqual(ret.search("What does error E05 mean?", 1, "bm25")[0]["section"], "errors_a")
        self.assertEqual(ret.search("batery temprature too high", 3, "vector")[0]["section"], "errors_a")
        top = ret.search("speed limit in aisles", 3, "hybrid")
        self.assertEqual(len(top), 3)
        self.assertEqual(top[0]["section"], "speed")
        self.assertIs(top[0], next(c for c in ret.chunks if c["id"] == top[0]["id"]))
        with self.assertRaises(ValueError):
            ret.search("x", 3, "magic")


class Task07_Answer(unittest.TestCase):
    """Task 7 - answer (lesson 3)"""

    def test_with_fake_llm(self):
        ret = R.Retriever(R.make_chunks(MANUAL, 60, 1))
        seen = []

        def fake(prompt):
            seen.append(prompt)
            return "See [2], also [1] and [2] again, not [9]."
        res = R.answer("What is the maximum payload?", ret, fake, k=3)
        self.assertEqual(len(seen), 1)
        self.assertEqual(res["prompt"], seen[0])
        self.assertEqual(len(res["retrieved"]), 3)
        self.assertEqual(res["sources"], [res["retrieved"][1], res["retrieved"][0]])
        self.assertEqual(res["answer"], "See [2], also [1] and [2] again, not [9].")

    def test_with_reader(self):
        ret = R.Retriever(R.make_chunks(MANUAL, 60, 1))
        res = R.answer("How long does charging from 20 to 100 percent take?", ret, OfflineReader())
        self.assertIn("90 minutes", res["answer"])
        self.assertTrue(res["sources"] and res["sources"][0].startswith("charging#"))


class Task08_RetrievalMetrics(unittest.TestCase):
    """Task 8 - recall_at_k and reciprocal_rank (lesson 4)"""

    def test_recall(self):
        self.assertEqual(R.recall_at_k(["a", "b", "c"], ["c"], 3), 1.0)
        self.assertEqual(R.recall_at_k(["a", "b", "c"], ["c"], 2), 0.0)
        self.assertIsNone(R.recall_at_k(["a"], [], 3))

    def test_reciprocal_rank(self):
        self.assertEqual(R.reciprocal_rank(["a", "b", "c"], ["b", "c"]), 0.5)
        self.assertEqual(R.reciprocal_rank(["x", "y"], ["b"]), 0.0)
        self.assertEqual(R.reciprocal_rank(["b"], ["b"]), 1.0)
        self.assertIsNone(R.reciprocal_rank(["b"], []))


class Task09_Grade(unittest.TestCase):
    """Task 9 - grade (lesson 4)"""

    def test_grades(self):
        ok = {"q": "?", "sections": ["specs"], "answer": ["120", "kg"]}
        none = {"q": "?", "sections": [], "answer": []}
        self.assertEqual(R.grade("The maximum is 120 KG. [1]", ok), "correct")
        self.assertEqual(R.grade("The maximum is 120. [1]", ok), "wrong")
        self.assertEqual(R.grade("I DON'T KNOW: the sources do not say.", ok), "abstained")
        self.assertEqual(R.grade(IDK, none), "correct")
        self.assertEqual(R.grade("It costs 20,000 euros.", none), "hallucinated")


class Task10_Evaluate(unittest.TestCase):
    """Task 10 - evaluate (lesson 4)"""

    def test_summary(self):
        ret = R.Retriever(R.make_chunks(MANUAL, 60, 1))
        qs = QUESTIONS[:4] + QUESTIONS[-2:]
        ev = R.evaluate(qs, ret, OfflineReader(), k=3, method="bm25")
        self.assertEqual(ev["n"], 6)
        self.assertEqual(set(ev["counts"]), {"correct", "wrong", "abstained", "hallucinated"})
        self.assertEqual(sum(ev["counts"].values()), 6)
        self.assertAlmostEqual(ev["accuracy"], ev["counts"]["correct"] / 6)
        self.assertEqual(len(ev["rows"]), 6)
        self.assertEqual(set(ev["rows"][0]), {"q", "grade", "answer", "sources"})
        self.assertTrue(0 <= ev["recall"] <= 1 and 0 <= ev["mrr"] <= ev["recall"] + 1e-12)

    def test_always_idk_system(self):
        ret = R.Retriever(R.make_chunks(MANUAL, 60, 1))
        ev = R.evaluate(QUESTIONS, ret, lambda p: IDK)
        n_unans = sum(1 for q in QUESTIONS if not q["sections"])
        self.assertEqual(ev["counts"]["correct"], n_unans)
        self.assertEqual(ev["counts"]["abstained"], len(QUESTIONS) - n_unans)
        self.assertEqual(ev["counts"]["hallucinated"], 0)


if __name__ == "__main__":
    unittest.main()
