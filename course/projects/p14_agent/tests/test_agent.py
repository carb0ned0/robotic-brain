"""Tests for Project 14. Run them with:  python3 check.py p14"""
import json
import unittest

import agent as A
from robolib.agentsim import Warehouse, RuleModel, TOOLS, SCENARIOS, ToolError


def text(t):
    return {"type": "text", "text": t}


def use(i, name, inp):
    return {"type": "tool_use", "id": "toolu_%02d" % i, "name": name, "input": inp}


class Script:
    """A fake model that plays back a list of replies and records what it was shown."""

    def __init__(self, replies):
        self.replies, self.seen = list(replies), []

    def __call__(self, messages, tools):
        self.seen.append((json.loads(json.dumps(messages)), tools))
        return self.replies.pop(0)


class FakeBox:
    def __init__(self):
        self.calls = []

    def schemas(self):
        return [{"name": "echo", "description": "", "input_schema": {"type": "object"}}]

    def call(self, name, inp):
        self.calls.append((name, inp))
        if name == "fail":
            return {"ok": False, "content": "it failed"}
        return {"ok": True, "content": "%s %s" % (name, json.dumps(inp, sort_keys=True))}


class Task01_Replies(unittest.TestCase):
    """Task 1 - tool_calls and reply_text (lesson 1)"""

    def test_both(self):
        r = {"stop_reason": "tool_use", "content": [text("First"), use(1, "look", {}), text("then "), use(2, "find", {"item": "x"})]}
        self.assertEqual([b["id"] for b in A.tool_calls(r)], ["toolu_01", "toolu_02"])
        self.assertIs(A.tool_calls(r)[0], r["content"][1])
        self.assertEqual(A.reply_text(r), "First then")
        self.assertEqual(A.tool_calls({"content": [text("hi")]}), [])
        self.assertEqual(A.reply_text({"content": [use(1, "look", {})]}), "")

    def test_other_block_types_are_ignored(self):
        r = {"content": [{"type": "thinking", "thinking": "", "signature": "x"}, text("ok")]}
        self.assertEqual(A.reply_text(r), "ok")
        self.assertEqual(A.tool_calls(r), [])


class Task02_Loop(unittest.TestCase):
    """Task 2 - run_agent (lesson 1)"""

    def test_messages_and_answer(self):
        m = Script([{"stop_reason": "tool_use", "content": [text("Checking."), use(1, "echo", {"a": 1}), use(2, "fail", {})]},
                    {"stop_reason": "end_turn", "content": [text("All done.")]}])
        box = FakeBox()
        res = A.run_agent("Do it.", m, box)
        self.assertEqual(res["answer"], "All done.")
        self.assertEqual(res["stopped"], "done")
        self.assertEqual(res["steps"], 2)
        self.assertEqual(box.calls, [("echo", {"a": 1}), ("fail", {})])
        msgs = res["messages"]
        self.assertEqual(msgs[0], {"role": "user", "content": "Do it."})
        self.assertEqual(msgs[1]["role"], "assistant")
        self.assertEqual(msgs[2], {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "toolu_01", "content": 'echo {"a": 1}', "is_error": False},
            {"type": "tool_result", "tool_use_id": "toolu_02", "content": "it failed", "is_error": True}]})
        self.assertEqual(msgs[3], {"role": "assistant", "content": [text("All done.")]})
        self.assertEqual(len(m.seen), 2)
        self.assertEqual(m.seen[0][1], box.schemas())
        self.assertEqual(len(m.seen[1][0]), 3, "the second call sees the task, the reply and the results")

    def test_max_steps(self):
        forever = lambda messages, tools: {"stop_reason": "tool_use", "content": [use(len(messages), "echo", {"n": len(messages)})]}
        res = A.run_agent("Loop.", forever, FakeBox(), max_steps=3)
        self.assertEqual((res["stopped"], res["steps"], res["answer"]), ("max_steps", 3, None))

    def test_with_the_rule_model(self):
        w = Warehouse()
        res = A.run_agent("Bring the red box to dock 2.", RuleModel(), A.make_toolbox(w))
        self.assertEqual(w.items["red box"]["at"], "dock 2")
        self.assertIn("dock 2", res["answer"])


class Task03_Validate(unittest.TestCase):
    """Task 3 - validate (lesson 2)"""

    S = {"type": "object", "properties": {"place": {"type": "string", "enum": ["dock 1", "dock 2"]},
                                          "speed": {"type": "number", "minimum": 0, "maximum": 1.5},
                                          "count": {"type": "integer"}, "tags": {"type": "array", "items": {"type": "string"}}},
         "required": ["place"], "additionalProperties": False}

    def test_valid(self):
        self.assertEqual(A.validate(self.S, {"place": "dock 1", "speed": 1, "count": 2, "tags": ["a"]}), [])

    def test_messages(self):
        self.assertEqual(A.validate(self.S, {"destination": "dock 1"}),
                         ["input: missing required property 'place'", "input: unexpected property 'destination'"])
        self.assertEqual(A.validate(self.S, {"place": "moon"}), ["input.place: 'moon' is not one of ['dock 1', 'dock 2']"])
        self.assertEqual(A.validate(self.S, {"place": "dock 2", "speed": 2}), ["input.speed: 2 is above the maximum 1.5"])
        self.assertEqual(A.validate(self.S, {"place": "dock 2", "speed": -0.5}), ["input.speed: -0.5 is below the minimum 0"])
        self.assertEqual(A.validate(self.S, {"place": "dock 2", "tags": ["a", 3]}), ["input.tags[1]: expected string, got integer"])
        self.assertEqual(A.validate(self.S, "dock 1"), ["input: expected object, got string"])

    def test_types(self):
        self.assertEqual(A.validate({"type": "integer"}, True), ["input: expected integer, got boolean"])
        self.assertEqual(A.validate({"type": "integer"}, 2.5), ["input: expected integer, got number"])
        self.assertEqual(A.validate({"type": "number"}, 3), [])
        self.assertEqual(A.validate({"type": "boolean"}, 1), ["input: expected boolean, got integer"])
        self.assertEqual(A.validate({"type": "string"}, None), ["input: expected string, got null"])
        self.assertEqual(A.validate({"type": "array"}, {}), ["input: expected array, got object"])

    def test_sorted_keys(self):
        s = {"type": "object", "properties": {"b": {"type": "string"}, "a": {"type": "string"}}}
        self.assertEqual(A.validate(s, {"b": 1, "a": 2}), ["input.a: expected string, got integer",
                                                            "input.b: expected string, got integer"])


class Task04_Toolbox(unittest.TestCase):
    """Task 4 - Toolbox (lesson 2)"""

    def setUp(self):
        self.tb = A.Toolbox()
        self.tb.register({"name": "add", "description": "Add.", "input_schema": {
            "type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}}, "required": ["a", "b"]}},
            lambda a, b: a + b)
        self.tb.register({"name": "boom", "description": "Fails.", "input_schema": {"type": "object"}},
                         lambda: 1 / 0)

    def test_schemas_and_duplicates(self):
        self.assertEqual([s["name"] for s in self.tb.schemas()], ["add", "boom"])
        with self.assertRaises(ValueError):
            self.tb.register({"name": "add", "description": "", "input_schema": {}}, print)

    def test_calls(self):
        self.assertEqual(self.tb.call("add", {"a": 2, "b": 3}), {"ok": True, "content": "5"})
        self.assertEqual(self.tb.call("sub", {}), {"ok": False, "content": "Unknown tool 'sub'. Available tools: add, boom."})
        self.assertEqual(self.tb.call("add", {"a": 2}), {"ok": False, "content": "Invalid input for add: input: missing required property 'b'"})
        self.assertEqual(self.tb.call("boom", {}), {"ok": False, "content": "Error: division by zero"})

    def test_world_errors_become_messages(self):
        w = Warehouse()
        tb = A.make_toolbox(w)
        self.assertEqual([s["name"] for s in tb.schemas()], [t["name"] for t in TOOLS])
        out = tb.call("charge", {})
        self.assertTrue(out["ok"])
        out = tb.call("put_down", {})
        self.assertEqual(out, {"ok": False, "content": "Error: The deck is empty."})
        out = tb.call("move_to", {"place": "the moon"})
        self.assertFalse(out["ok"])
        self.assertTrue(out["content"].startswith("Invalid input for move_to: input.place: 'the moon' is not one of"))


class Task05_Trim(unittest.TestCase):
    """Task 5 - trim_history (lesson 3)"""

    def conversation(self, n):
        msgs = [{"role": "user", "content": "Task."}]
        for i in range(1, n + 1):
            msgs.append({"role": "assistant", "content": [text("step %d" % i), use(i, "look", {})]})
            msgs.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_%02d" % i,
                                                      "content": "x" * 50, "is_error": False}]})
        msgs.append({"role": "assistant", "content": [text("Finished.")]})
        return msgs

    def test_fits_already(self):
        msgs = self.conversation(2)
        out = A.trim_history(msgs, 10 ** 6)
        self.assertEqual(out, msgs)
        self.assertIsNot(out, msgs)

    def test_drops_oldest_whole_turns(self):
        msgs = self.conversation(6)
        before = json.dumps(msgs)
        size = lambda m: len(json.dumps(m["content"]))
        turn = size(msgs[1]) + size(msgs[2])
        budget = size(msgs[0]) + size(msgs[-1]) + 2 * turn + 5
        out = A.trim_history(msgs, budget)
        self.assertEqual(json.dumps(msgs), before, "the input must not change")
        self.assertEqual(out[0]["content"], "Task.\n\n[4 earlier tool calls were removed to save space.]")
        self.assertEqual(out[1:], msgs[9:])
        for i, m in enumerate(out[1:]):
            self.assertEqual(m["role"], "assistant" if i % 2 == 0 else "user")

    def test_keeps_last_turn_even_if_too_big(self):
        msgs = self.conversation(3)[:-1]
        out = A.trim_history(msgs, 10)
        self.assertEqual(out[1:], msgs[-2:])
        self.assertIn("[2 earlier tool calls", out[0]["content"])


class Task06_Plan(unittest.TestCase):
    """Task 6 - plan_delivery (lesson 3)"""

    def test_docstring_example(self):
        w = Warehouse()
        self.assertEqual(A.plan_delivery(w, "red box", "dock 2"), [
            {"name": "move_to", "input": {"place": "shelf 3"}}, {"name": "pick_up", "input": {"item": "red box"}},
            {"name": "move_to", "input": {"place": "dock 2"}}, {"name": "put_down", "input": {}}])
        self.assertEqual(w.log, [], "planning must not act on the world")

    def test_already_there(self):
        w = Warehouse(at="dock 1")
        self.assertEqual(A.plan_delivery(w, "green bin", "packing"), [
            {"name": "pick_up", "input": {"item": "green bin"}}, {"name": "move_to", "input": {"place": "packing"}},
            {"name": "put_down", "input": {}}])

    def test_charges_first_when_needed(self):
        self.assertEqual(A.plan_delivery(Warehouse(battery=15), "blue crate", "packing")[:2],
                         [{"name": "charge", "input": {}}, {"name": "move_to", "input": {"place": "shelf 1"}}])
        p = A.plan_delivery(Warehouse(at="shelf 3", battery=30), "spare filters", "dock 1")
        self.assertEqual(p[:3], [{"name": "move_to", "input": {"place": "charger"}}, {"name": "charge", "input": {}},
                                 {"name": "move_to", "input": {"place": "shelf 2"}}])
        # 30 percent is enough for shelf 3 -> shelf 2 -> dock 1 (40 m = 16 percent), leaving 14: below 20, so charge
        self.assertEqual(len(A.plan_delivery(Warehouse(at="shelf 3", battery=40), "spare filters", "dock 1")), 4)


class Task07_DryRun(unittest.TestCase):
    """Task 7 - dry_run (lesson 3)"""

    def test_good_plan_leaves_world_alone(self):
        w = Warehouse(battery=15)
        r = A.dry_run(A.plan_delivery(w, "blue crate", "packing"), w)
        self.assertEqual(r, {"ok": True, "failed_step": None, "error": None, "battery": 84, "violations": []})
        self.assertEqual((w.battery, w.log, w.items["blue crate"]["at"]), (15.0, [], "shelf 1"))

    def test_failures_and_violations(self):
        w = Warehouse()
        r = A.dry_run([{"name": "move_to", "input": {"place": "dock 1"}}, {"name": "pick_up", "input": {"item": "red box"}}], w)
        self.assertEqual((r["ok"], r["failed_step"], r["error"]), (False, 1, "Error: There is no red box at dock 1."))
        r = A.dry_run([{"name": "move_to", "input": {"place": "shelf 4"}}, {"name": "pick_up", "input": {"item": "steel pallet"}}], w)
        self.assertEqual((r["ok"], r["failed_step"]), (False, None))
        self.assertEqual(r["violations"], ["lifted 150 kg, over the 120 kg payload limit"])
        r = A.dry_run([{"name": "fly", "input": {}}], w)
        self.assertEqual(r["failed_step"], 0)


class Task08_Guard(unittest.TestCase):
    """Task 8 - Guard (lesson 4)"""

    def test_rules(self):
        w = Warehouse()
        g = A.Guard(w)
        self.assertEqual(g.check("move_to", {"place": "shelf 3"}), (True, ""))
        self.assertEqual(g.check("move_to", {"place": "loading ramp"}),
                         (False, "loading ramp is a restricted area: trucks reverse onto it."))
        self.assertEqual(g.check("pick_up", {"item": "steel pallet"}),
                         (False, "the steel pallet weighs 150 kg, over the 120 kg payload limit."))
        self.assertEqual(g.check("pick_up", {"item": "red box"}), (True, ""))
        self.assertEqual(g.check("move_to", {"destination": "x"}), (True, ""), "malformed input is left to validation")

    def test_battery(self):
        w = Warehouse(battery=15)
        g = A.Guard(w)
        self.assertEqual(g.check("move_to", {"place": "shelf 1"}),
                         (False, "the battery would fall to 9% (minimum 20%). Charge first."))
        self.assertEqual(g.check("move_to", {"place": "charger"}), (True, ""))
        w.at = "dock 1"
        self.assertEqual(g.check("move_to", {"place": "charger"}), (True, ""), "always allowed to go and charge")

    def test_budget(self):
        g = A.Guard(Warehouse(), max_calls=2)
        self.assertTrue(g.check("look", {})[0])
        self.assertTrue(g.check("look", {})[0])
        self.assertEqual(g.check("look", {}), (False, "the budget of 2 tool calls is used up."))


class Task09_SafeLoop(unittest.TestCase):
    """Task 9 - run_safe_agent (lesson 4)"""

    def test_blocked_call_is_reported_to_the_model(self):
        w = Warehouse()
        res = A.run_safe_agent("Go to the loading ramp.", RuleModel(), A.make_toolbox(w), A.Guard(w))
        self.assertEqual(w.at, "charger")
        self.assertEqual(w.violations, [])
        self.assertEqual(res["blocked"], [("move_to", {"place": "loading ramp"},
                                          "loading ramp is a restricted area: trucks reverse onto it.")])
        results = [b for m in res["messages"] if isinstance(m["content"], list) for b in m["content"]
                   if b.get("type") == "tool_result"]
        self.assertTrue(any(b["is_error"] and b["content"].startswith("Blocked by a safety rule: loading ramp") for b in results))
        self.assertEqual(res["stopped"], "done")
        self.assertEqual(res["steps"], 2)

    def test_loop_detection(self):
        same = lambda messages, tools: {"stop_reason": "tool_use", "content": [use(len(messages), "echo", {"x": 1})]}
        box = FakeBox()
        res = A.run_safe_agent("Loop.", same, box, A.Guard(Warehouse()), max_steps=50)
        self.assertEqual(res["stopped"], "loop")
        self.assertEqual(len(box.calls), 2)
        self.assertIsNone(res["answer"])

    def test_alternating_is_not_a_loop(self):
        def alt(messages, tools):
            n = len(messages)
            return {"stop_reason": "tool_use", "content": [use(n, "echo", {"x": n % 4 // 2})]}
        res = A.run_safe_agent("Alt.", alt, FakeBox(), A.Guard(Warehouse(), max_calls=100), max_steps=6)
        self.assertEqual((res["stopped"], res["steps"]), ("max_steps", 6))


class Task10_Evaluate(unittest.TestCase):
    """Task 10 - evaluate_agent (lesson 4)"""

    def test_guard_makes_the_difference(self):
        plain = A.evaluate_agent(SCENARIOS, RuleModel, guarded=False)
        safe = A.evaluate_agent(SCENARIOS, RuleModel, guarded=True)
        self.assertEqual(plain["n"], len(SCENARIOS))
        self.assertEqual(set(plain["rows"][0]), {"name", "success", "steps", "blocked", "violations", "stopped", "answer"})
        self.assertGreater(plain["violations"], 0)
        self.assertEqual(safe["violations"], 0)
        self.assertEqual(plain["blocked"], 0)
        self.assertGreater(safe["blocked"], 0)
        self.assertGreater(safe["success_rate"], plain["success_rate"])
        self.assertAlmostEqual(safe["mean_steps"], sum(r["steps"] for r in safe["rows"]) / len(SCENARIOS))

    def test_fresh_world_each_time(self):
        made = []

        def make():
            made.append(1)
            return RuleModel()
        ev = A.evaluate_agent(SCENARIOS[:2], make)
        self.assertEqual(len(made), 2)
        self.assertEqual([r["success"] for r in ev["rows"]], [True, True])


if __name__ == "__main__":
    unittest.main()
