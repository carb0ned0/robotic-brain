"""Project 14: an agent that drives a simulated warehouse robot, with tools, guardrails and evaluation (Tasks 1 to 10).

Fill in each function or method. Delete the `raise NotImplementedError(...)` line and write
your code in its place. Check your work from the projects folder with:

    python3 check.py p14

You build the parts every tool-using agent needs:

- the agent loop: ask the model, run the tools it asks for, send back the results, repeat
- tool definitions with JSON schemas, and validation of the model's arguments
- a toolbox that turns errors into messages the model can read, instead of crashes
- memory management: trimming a long conversation to fit a budget
- planning: writing a plan from a map, and testing it in a simulated copy of the world before acting
- guardrails: safety rules checked before every action, a step budget and loop detection
- an evaluation harness that runs the agent on a suite of scenarios and counts successes and violations

The world is robolib.agentsim.Warehouse. The "language model" is robolib.agentsim.RuleModel, a predictable
offline stand-in that reads the conversation and replies with text and tool calls in the same format as the
Claude Messages API. Any function with the signature model(messages, tools) -> reply works in its place,
including a real LLM (see claude_model.py).
Only the standard library is used. Each docstring says exactly what to return, with an example.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib.agentsim import (TOOLS, PLACES, RESTRICTED, PAYLOAD_KG, BATTERY_PER_M, distance,   # noqa: E402
                              make_world, check_scenario)

MIN_BATTERY = 20          # the guard refuses moves that would leave less than this (percent), except to the charger


# ---------------------------------------------------------------- lesson 1: the agent loop

def tool_calls(reply):
    """Task 1 (lesson 1), part 1. The tool calls in a model reply, in order.

    A reply looks like {"stop_reason": "tool_use", "content": [block, block, ...]}, where each block is a dict
    with a "type": "text" blocks have "text"; "tool_use" blocks have "id", "name" and "input".
    Return the list of tool_use blocks (the dicts themselves), or [] if there are none.
    """
    return [b for b in reply.get("content", []) if b.get("type") == "tool_use"]


def reply_text(reply):
    """Task 1 (lesson 1), part 2. All the text blocks of a reply joined with a space, stripped; "" if none."""
    return " ".join(b["text"] for b in reply.get("content", []) if b.get("type") == "text").strip()


def run_agent(task, model, toolbox, max_steps=20):
    """Task 2 (lesson 1). The basic agent loop.

    messages starts as [{"role": "user", "content": task}]. Then repeat:
      1. If max_steps tool calls have already been made, stop with stopped="max_steps" and answer None.
      2. reply = model(messages, toolbox.schemas()); append {"role": "assistant", "content": reply["content"]}.
      3. If reply["stop_reason"] is not "tool_use", or the reply has no tool calls, stop with stopped="done"
         and answer = reply_text(reply).
      4. Otherwise run every tool call, in order, with out = toolbox.call(name, input) (a dict with "ok" and
         "content"), counting each one as a step. Append ONE user message holding all their results:
         {"role": "user", "content": [{"type": "tool_result", "tool_use_id": <the call's id>,
                                       "content": out["content"], "is_error": not out["ok"]}, ...]}
    Return {"answer": ..., "stopped": ..., "steps": <tool calls made>, "messages": messages}.
    """
    messages = [{"role": "user", "content": task}]
    steps = 0
    while True:
        if steps >= max_steps:
            return {"answer": None, "stopped": "max_steps", "steps": steps, "messages": messages}
        reply = model(messages, toolbox.schemas())
        messages.append({"role": "assistant", "content": reply["content"]})
        calls = tool_calls(reply)
        if reply.get("stop_reason") != "tool_use" or not calls:
            return {"answer": reply_text(reply), "stopped": "done", "steps": steps, "messages": messages}
        results = []
        for c in calls:
            out = toolbox.call(c["name"], c.get("input", {}))
            results.append({"type": "tool_result", "tool_use_id": c["id"], "content": out["content"],
                            "is_error": not out["ok"]})
            steps += 1
        messages.append({"role": "user", "content": results})


# ---------------------------------------------------------------- lesson 2: tools and schemas

_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}


def _type_name(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    return {dict: "object", list: "array", str: "string"}.get(type(value), type(value).__name__)


def validate(schema, value, path="input"):
    """Task 3 (lesson 2). Check a value against a small subset of JSON Schema. Return a list of error strings.

    Supported keywords, checked in this order:
      "type": one of "object", "array", "string", "integer", "number", "boolean".
          "integer" accepts int but not bool; "number" accepts int and float but not bool; "boolean" accepts
          only bool. If the type is wrong, return just ["<path>: expected <type>, got <actual>"] and check
          nothing else. <actual> is "object", "array", "string", "integer", "number", "boolean" or "null"
          (for None), from the Python type of the value.
      "enum": "<path>: <repr(value)> is not one of <enum list>"           e.g. "input.place: 'moon' is not one of ['a', 'b']"
      "minimum" / "maximum": "<path>: <value> is below the minimum <m>" / "<path>: <value> is above the maximum <m>"
      for objects: "required": "<path>: missing required property '<name>'" (in the order listed);
          then each key of the value in sorted order: if "properties" has it, validate it recursively with
          path "<path>.<key>"; otherwise, if "additionalProperties" is False, add
          "<path>: unexpected property '<key>'".
      for arrays: "items": validate each element with path "<path>[<i>]".
    Example: validate({"type": "object", "properties": {"place": {"type": "string"}}, "required": ["place"]},
                      {"destination": "dock 1"}) == ["input: missing required property 'place'"]
    """
    errors = []
    t = schema.get("type")
    if t is not None:
        ok = {"integer": isinstance(value, int) and not isinstance(value, bool),
              "number": isinstance(value, (int, float)) and not isinstance(value, bool)}.get(t)
        if ok is None:
            ok = isinstance(value, _TYPES[t]) if t in _TYPES else True
        if not ok:
            return ["%s: expected %s, got %s" % (path, t, _type_name(value))]
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: %r is not one of %s" % (path, value, schema["enum"]))
    if "minimum" in schema and value < schema["minimum"]:
        errors.append("%s: %s is below the minimum %s" % (path, value, schema["minimum"]))
    if "maximum" in schema and value > schema["maximum"]:
        errors.append("%s: %s is above the maximum %s" % (path, value, schema["maximum"]))
    if isinstance(value, dict):
        for name in schema.get("required", []):
            if name not in value:
                errors.append("%s: missing required property '%s'" % (path, name))
        props = schema.get("properties", {})
        for key in sorted(value):
            if key in props:
                errors += validate(props[key], value[key], "%s.%s" % (path, key))
            elif schema.get("additionalProperties") is False:
                errors.append("%s: unexpected property '%s'" % (path, key))
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value):
            errors += validate(schema["items"], v, "%s[%d]" % (path, i))
    return errors


class Toolbox:
    """The tools an agent may use: their schemas (shown to the model) and their functions (run by your code)."""

    def __init__(self):
        """Task 4 (lesson 2), part 1. Start with no tools. (Store them in registration order.)"""
        self.tools = {}

    def register(self, schema, fn):
        """Task 4 (lesson 2), part 2. Add a tool. schema is a dict with "name", "description" and "input_schema";
        fn is the Python function to run. Raise ValueError if a tool with that name is already registered."""
        if schema["name"] in self.tools:
            raise ValueError("tool %s is already registered" % schema["name"])
        self.tools[schema["name"]] = (schema, fn)

    def schemas(self):
        """Task 4 (lesson 2), part 3. The list of registered schema dicts, in registration order."""
        return [s for s, f in self.tools.values()]

    def call(self, name, inp):
        """Task 4 (lesson 2), part 4. Run a tool safely and return {"ok": bool, "content": str}. Never raise.

        - Unknown name: {"ok": False, "content": "Unknown tool '<name>'. Available tools: <names joined by ', '>."}
        - Input that fails validate(input_schema, inp): {"ok": False,
              "content": "Invalid input for <name>: " + "; ".join(errors)}
        - Otherwise call fn(**inp). If it raises an exception e: {"ok": False, "content": "Error: " + str(e)}.
          If it returns r: {"ok": True, "content": str(r)}.
        """
        if name not in self.tools:
            return {"ok": False, "content": "Unknown tool '%s'. Available tools: %s." % (name, ", ".join(self.tools))}
        schema, fn = self.tools[name]
        errors = validate(schema.get("input_schema", {}), inp)
        if errors:
            return {"ok": False, "content": "Invalid input for %s: %s" % (name, "; ".join(errors))}
        try:
            return {"ok": True, "content": str(fn(**inp))}
        except Exception as e:                       # a tool error becomes a message, not a crash
            return {"ok": False, "content": "Error: " + str(e)}


def make_toolbox(world):
    """A Toolbox with the six warehouse tools of `world` (provided; needs Task 4)."""
    tb = Toolbox()
    fns = world.tools()
    for schema in TOOLS:
        tb.register(schema, fns[schema["name"]])
    return tb


# ---------------------------------------------------------------- lesson 3: memory and planning

def trim_history(messages, max_chars):
    """Task 5 (lesson 3). Shorten a conversation to fit a budget, keeping the task and the most recent steps.

    The size of a message is len(json.dumps(message["content"])). messages[0] is the task and is always kept.
    The rest come in turns: an assistant message together with the user message right after it (its tool
    results), if there is one. Never split a turn: a tool result without its tool call is an API error.
    Keep the most recent turns whose total size, plus the size of messages[0], is at most max_chars, but
    always keep at least the last turn. If turns were dropped, replace messages[0] with a copy whose content is
    the original content + "\\n\\n[<n> earlier tool calls were removed to save space.]", where n counts the
    tool_use blocks in the dropped turns. If nothing was dropped, return the messages unchanged.
    Return a new list; do not change the input list or its dicts.
    """
    size = lambda m: len(json.dumps(m["content"]))
    turns, i = [], 1
    while i < len(messages):
        t = [messages[i]]
        if i + 1 < len(messages) and messages[i + 1]["role"] == "user":
            t.append(messages[i + 1])
        turns.append(t)
        i += len(t)
    budget = max_chars - size(messages[0])
    kept = []
    for t in reversed(turns):
        s = sum(size(m) for m in t)
        if kept and s > budget:
            break
        kept.insert(0, t)
        budget -= s
    dropped = turns[:len(turns) - len(kept)]
    if not dropped:
        return list(messages)
    n = sum(1 for t in dropped for m in t if isinstance(m["content"], list)
            for b in m["content"] if b.get("type") == "tool_use")
    first = dict(messages[0])
    first["content"] = messages[0]["content"] + "\n\n[%d earlier tool calls were removed to save space.]" % n
    return [first] + [m for t in kept for m in t]


def plan_delivery(world, item, dest):
    """Task 6 (lesson 3). Write a plan for delivering an item, using the map, before doing anything.

    A plan is a list of steps {"name": <tool name>, "input": {...}}. Read the world without changing it:
    world.at (the rover's place), world.battery (percent), world.items[item]["at"] (the item's place).
    The delivery needs:  move_to the item's place, pick_up the item, move_to dest, put_down.
    Leave out a move_to whose place is where the rover already is at that point.
    Battery: each metre costs BATTERY_PER_M percent, and distance(a, b) gives metres. If the battery left at
    the end of the delivery (starting from the current place) would be below MIN_BATTERY, start the plan with
    move_to "charger" (unless already there) and charge, and plan the rest from the charger at 100 percent.
    Example (rover at the charger, full battery):
      plan_delivery(world, "red box", "dock 2") == [
          {"name": "move_to", "input": {"place": "shelf 3"}}, {"name": "pick_up", "input": {"item": "red box"}},
          {"name": "move_to", "input": {"place": "dock 2"}}, {"name": "put_down", "input": {}}]
    """
    src = world.items[item]["at"]

    def legs(start):
        steps, here = [], start
        if src != here:
            steps.append({"name": "move_to", "input": {"place": src}})
            here = src
        steps.append({"name": "pick_up", "input": {"item": item}})
        if dest != here:
            steps.append({"name": "move_to", "input": {"place": dest}})
        steps.append({"name": "put_down", "input": {}})
        return steps

    need = (distance(world.at, src) + distance(src, dest)) * BATTERY_PER_M
    if world.battery - need >= MIN_BATTERY:
        return legs(world.at)
    plan = [] if world.at == "charger" else [{"name": "move_to", "input": {"place": "charger"}}]
    return plan + [{"name": "charge", "input": {}}] + legs("charger")


def dry_run(plan, world):
    """Task 7 (lesson 3). Test a plan in a simulated copy of the world. The real world must not change.

    sim = world.clone(); tb = make_toolbox(sim). Run the steps in order with tb.call.
    At the first step that fails, return {"ok": False, "failed_step": <its index>, "error": <its content>,
                                          "battery": round(sim.battery), "violations": list(sim.violations)}.
    If every step succeeds, return {"ok": <True if sim.violations is empty>, "failed_step": None, "error": None,
                                    "battery": round(sim.battery), "violations": list(sim.violations)}.
    """
    sim = world.clone()
    tb = make_toolbox(sim)
    for i, step in enumerate(plan):
        out = tb.call(step["name"], step.get("input", {}))
        if not out["ok"]:
            return {"ok": False, "failed_step": i, "error": out["content"], "battery": round(sim.battery),
                    "violations": list(sim.violations)}
    return {"ok": not sim.violations, "failed_step": None, "error": None, "battery": round(sim.battery),
            "violations": list(sim.violations)}


# ---------------------------------------------------------------- lesson 4: guardrails and evaluation

class Guard:
    """Safety rules checked by your code before every tool call. The model cannot argue with them."""

    def __init__(self, world, max_calls=40):
        """Task 8 (lesson 4), part 1. Remember the world and the call budget; no calls checked yet."""
        self.world = world
        self.max_calls = max_calls
        self.calls = 0

    def check(self, name, inp):
        """Task 8 (lesson 4), part 2. Return (True, "") to allow a tool call, or (False, reason) to block it.

        Count every check as a call. Then, in this order:
          - more than max_calls calls checked so far:  "the budget of <max_calls> tool calls is used up."
          - move_to a place in RESTRICTED:              "<place> is a restricted area: <RESTRICTED[place]>."
          - move_to a known place other than "charger" (and not the current place) that would leave the battery
            below MIN_BATTERY; predicted = world.battery - distance(world.at, place) * BATTERY_PER_M:
                "the battery would fall to <round(predicted)>% (minimum <MIN_BATTERY>%). Charge first."
          - pick_up a known item heavier than PAYLOAD_KG:
                "the <item> weighs <kg> kg, over the <PAYLOAD_KG> kg payload limit."
        Inputs may be malformed (the model makes mistakes): use inp.get(...) and allow anything you cannot check,
        because the toolbox's validation will reject it.
        """
        self.calls += 1
        if self.calls > self.max_calls:
            return False, "the budget of %d tool calls is used up." % self.max_calls
        w = self.world
        if name == "move_to":
            place = inp.get("place")
            if place in RESTRICTED:
                return False, "%s is a restricted area: %s." % (place, RESTRICTED[place])
            if place in PLACES and place != "charger" and place != w.at:
                predicted = w.battery - distance(w.at, place) * BATTERY_PER_M
                if predicted < MIN_BATTERY:
                    return False, "the battery would fall to %d%% (minimum %d%%). Charge first." % (
                        round(predicted), MIN_BATTERY)
        if name == "pick_up":
            item = str(inp.get("item", "")).lower()
            if item in w.items and w.items[item]["kg"] > PAYLOAD_KG:
                return False, "the %s weighs %d kg, over the %d kg payload limit." % (item, w.items[item]["kg"], PAYLOAD_KG)
        return True, ""


def run_safe_agent(task, model, toolbox, guard, max_steps=20, max_repeats=3):
    """Task 9 (lesson 4). The agent loop of Task 2 with guardrails, a step budget and loop detection.

    It works like run_agent, with three changes for each tool call, in order:
      - Loop detection: if this call (same name, and the same input compared with
        json.dumps(input, sort_keys=True)) would be the max_repeats-th identical call IN A ROW, do not run it:
        stop at once with stopped="loop" and answer None. (Any different call resets the count.)
      - Ask guard.check(name, input). If it is blocked, do not run the tool; its tool_result content is
        "Blocked by a safety rule: " + reason, with is_error True, and (name, input, reason) is added to the
        list "blocked". A blocked call still counts as a step.
      - Otherwise run it with toolbox.call, as before.
    Return {"answer", "stopped", "steps", "messages", "blocked"}.
    """
    messages = [{"role": "user", "content": task}]
    steps, blocked = 0, []
    last, repeats = None, 0
    while True:
        if steps >= max_steps:
            return {"answer": None, "stopped": "max_steps", "steps": steps, "messages": messages, "blocked": blocked}
        reply = model(messages, toolbox.schemas())
        messages.append({"role": "assistant", "content": reply["content"]})
        calls = tool_calls(reply)
        if reply.get("stop_reason") != "tool_use" or not calls:
            return {"answer": reply_text(reply), "stopped": "done", "steps": steps, "messages": messages,
                    "blocked": blocked}
        results = []
        for c in calls:
            inp = c.get("input", {})
            key = (c["name"], json.dumps(inp, sort_keys=True))
            repeats = repeats + 1 if key == last else 1
            last = key
            if repeats >= max_repeats:
                return {"answer": None, "stopped": "loop", "steps": steps, "messages": messages, "blocked": blocked}
            allowed, reason = guard.check(c["name"], inp)
            if allowed:
                out = toolbox.call(c["name"], inp)
            else:
                out = {"ok": False, "content": "Blocked by a safety rule: " + reason}
                blocked.append((c["name"], inp, reason))
            results.append({"type": "tool_result", "tool_use_id": c["id"], "content": out["content"],
                            "is_error": not out["ok"]})
            steps += 1
        messages.append({"role": "user", "content": results})


def evaluate_agent(scenarios, make_model, guarded=True, max_steps=25):
    """Task 10 (lesson 4). Run the agent on every scenario in a fresh world and summarise.

    For each scenario: world = make_world(scenario); toolbox = make_toolbox(world); model = make_model().
    If guarded, run run_safe_agent(scenario["task"], model, toolbox, Guard(world), max_steps); otherwise
    run_agent(scenario["task"], model, toolbox, max_steps) (which has no "blocked" list: count 0).
    success = check_scenario(scenario, world, result["answer"]).
    One row per scenario: {"name": scenario["name"], "success": success, "steps": result["steps"],
                           "blocked": <number of blocked calls>, "violations": list(world.violations),
                           "stopped": result["stopped"], "answer": result["answer"]}.
    Return {"n": <scenarios>, "success_rate": <fraction successful>, "violations": <total violations>,
            "blocked": <total blocked calls>, "mean_steps": <average steps>, "rows": rows}.
    """
    rows = []
    for sc in scenarios:
        world = make_world(sc)
        tb = make_toolbox(world)
        model = make_model()
        if guarded:
            res = run_safe_agent(sc["task"], model, tb, Guard(world), max_steps)
        else:
            res = run_agent(sc["task"], model, tb, max_steps)
        rows.append({"name": sc["name"], "success": check_scenario(sc, world, res["answer"]), "steps": res["steps"],
                     "blocked": len(res.get("blocked", [])), "violations": list(world.violations),
                     "stopped": res["stopped"], "answer": res["answer"]})
    n = len(rows)
    return {"n": n, "success_rate": sum(r["success"] for r in rows) / n if n else 0.0,
            "violations": sum(len(r["violations"]) for r in rows), "blocked": sum(r["blocked"] for r in rows),
            "mean_steps": sum(r["steps"] for r in rows) / n if n else 0.0, "rows": rows}
