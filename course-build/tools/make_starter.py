#!/usr/bin/env python3
"""Generate a project's starter file and solution file from one master file.

    python3 tools/make_starter.py                 every master in projects-src/
    python3 tools/make_starter.py p02_robomath    one project

Masters live in projects-src/<project dir>/<file>.py and are written with the
starter's module docstring and the reference code. Every function, method or
class whose docstring starts with "Task N" is a task:

  starter   keeps each task's signature and docstring and replaces its body with
            raise NotImplementedError("Task N: name")
  solution  is the master with its module docstring swapped for a short note

Outputs go to <projects>/<project dir>/<file>.py and .../solution/<file>.py.
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "projects-src"
DEST = ROOT.parent / "course" / "projects"


def docstring_node(node):
    body = getattr(node, "body", None)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        return body[0]
    return None


def task_of(node):
    m = re.match(r"Task (\d+)", ast.get_docstring(node) or "")
    return m.group(1) if m else None


def make(text, project_num, name):
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    edits = []
    tasks = set()

    def stub(fn, label):
        dn = docstring_node(fn)
        start = dn.end_lineno if dn else fn.body[0].lineno - 1
        indent = " " * fn.body[0].col_offset
        edits.append((start, fn.end_lineno, '%sraise NotImplementedError("%s")\n' % (indent, label)))

    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and task_of(node):
            stub(node, "Task %s: %s" % (task_of(node), node.name))
            tasks.add(int(task_of(node)))
        elif isinstance(node, ast.ClassDef):
            whole = task_of(node)
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef) and (whole or task_of(sub)):
                    t = task_of(sub) or whole
                    stub(sub, "Task %s: %s.%s" % (t, node.name, sub.name))
                    tasks.add(int(t))
    for start, end, rep in sorted(edits, reverse=True):
        lines[start:end] = [rep]
    starter = "".join(lines)

    md = docstring_node(tree)
    sol_lines = text.splitlines(keepends=True)
    note = '"""Project %d: reference solution for %s. Try the tasks yourself before reading this!"""\n' % (project_num, name)
    sol_lines[md.lineno - 1:md.end_lineno] = [note]
    solution = "".join(sol_lines)
    for label, src in (("starter", starter), ("solution", solution)):
        ast.parse(src, feature_version=(3, 9))
    return starter, solution, sorted(tasks)


def main(args):
    dirs = [SRC / a for a in args] if args else sorted(d for d in SRC.iterdir() if d.is_dir())
    for d in dirs:
        num = int(d.name[1:3])
        for master in sorted(d.glob("*.py")):
            starter, solution, tasks = make(master.read_text("utf-8"), num, master.name)
            out = DEST / d.name
            (out / "solution").mkdir(parents=True, exist_ok=True)
            (out / master.name).write_text(starter, "utf-8")
            (out / "solution" / master.name).write_text(solution, "utf-8")
            print("%s/%s: tasks %s" % (d.name, master.name, ", ".join(map(str, tasks)) or "none"))


if __name__ == "__main__":
    main(sys.argv[1:])
