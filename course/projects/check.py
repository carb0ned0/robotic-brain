#!/usr/bin/env python3
"""Run a project's tests and show which tasks pass.

Usage (from this projects folder):
    python3 check.py p01              test YOUR code in p01_*/
    python3 check.py p01 --solution   test the reference solution instead
    python3 check.py p01 -v           also show full error details
    python3 check.py --all            test every project (add --solution to test solutions)
    python3 check.py --list           list the projects

On Windows use "py" or "python" instead of "python3".
"""
import os
import subprocess
import sys
import traceback
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def projects():
    return [d for d in sorted(HERE.iterdir()) if d.is_dir() and d.name[:1] == "p" and d.name[1:3].isdigit()]


def find_project(pid):
    pid = pid.lower().strip().rstrip("/\\")
    if pid.isdigit():
        pid = "p%02d" % int(pid)
    if pid[:1] == "p" and pid[1:].isdigit():
        pid = "p%02d" % int(pid[1:])
    for d in projects():
        if d.name == pid or d.name.startswith(pid + "_") or d.name == pid.split("_")[0]:
            return d
    return None


def title_of(project_dir):
    readme = project_dir / "README.md"
    if readme.exists():
        for line in readme.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    return project_dir.name


class Collect(unittest.TestResult):
    """Collects results grouped by test class (one class = one task)."""

    def __init__(self):
        super().__init__()
        self.groups = {}

    def _add(self, test, status, err=None):
        cls = type(test)
        key = cls.__name__
        if key == "_FailedTest":
            key = "_import_" + test._testMethodName
        self.groups.setdefault(key, {"cls": cls, "test": test, "items": []})["items"].append((test, status, err))

    def addSuccess(self, test):
        self._add(test, "ok")

    def addFailure(self, test, err):
        self._add(test, "fail", err)

    def addError(self, test, err):
        self._add(test, "error", err)

    def addSkip(self, test, reason):
        self._add(test, "skip", reason)


def short_message(err):
    etype, value, _tb = err
    if etype is NotImplementedError:
        return "not started yet (%s)" % (value or "TODO")
    text = str(value).strip()
    first = text.splitlines()[0] if text else ""
    return ("%s: %s" % (etype.__name__, first))[:300]


def label_for(group):
    cls = group["cls"]
    doc = (cls.__doc__ or "").strip().splitlines()
    return doc[0].strip() if doc else cls.__name__.replace("_", " ")


def run_inner(project_dir, solution, verbose):
    os.chdir(str(project_dir))
    paths = [str(project_dir), str(HERE)]
    if solution:
        paths.insert(0, str(project_dir / "solution"))
    for p in reversed(paths):
        sys.path.insert(0, p)
    tests_dir = project_dir / "tests"
    loader = unittest.TestLoader()
    suite = loader.discover(str(tests_dir), pattern="test_*.py", top_level_dir=str(tests_dir))
    result = Collect()
    suite.run(result)

    who = "the reference solution" if solution else "your code"
    print("\n%s  (testing %s)" % (title_of(project_dir), who))
    print("-" * 64)
    passed = 0
    total = 0
    next_up = None
    import_problems = [g for k, g in result.groups.items() if k.startswith("_import_")]
    for g in import_problems:
        _t, _s, err = g["items"][0]
        print("  [ERROR] could not load the tests for '%s':" % g["test"]._testMethodName)
        tb = "".join(traceback.format_exception(*err)) if isinstance(err, tuple) else str(err)
        lines = [l for l in tb.strip().splitlines() if l.strip()]
        for l in lines[-6:]:
            print("          " + l)
        print("          (Usually a syntax error or a typo in your file. Fix it and run again.)")
    for key in sorted(k for k in result.groups if not k.startswith("_import_")):
        g = result.groups[key]
        total += 1
        items = g["items"]
        ok = sum(1 for _t, s, _e in items if s == "ok")
        fails = [(t, s, e) for t, s, e in items if s in ("fail", "error")]
        label = label_for(g)
        if not fails:
            passed += 1
            print("  [PASS] %s" % label)
        else:
            if next_up is None:
                next_up = label
            print("  [FAIL] %s   (%d of %d checks pass)" % (label, ok, len(items)))
            t, _s, err = fails[0]
            print("         %s" % short_message(err))
            if verbose:
                for t, _s, err in fails:
                    print("         --- %s ---" % t._testMethodName)
                    for line in "".join(traceback.format_exception(*err)).rstrip().splitlines()[-8:]:
                        print("         " + line)
    print("-" * 64)
    if import_problems:
        print("Result: the tests could not run. See the error above.")
        return 2
    print("Result: %d of %d tasks passing." % (passed, total))
    if next_up:
        print("Next up: %s" % next_up)
        if not verbose:
            print("Tip: add -v to see full details of what went wrong.")
    elif total:
        print("All tasks pass. Brilliant! Now try the demo and the stretch goals in the README.")
    return 0 if passed == total and total else 1


def main(argv):
    args = [a for a in argv if not a.startswith("-")]
    flags = [a for a in argv if a.startswith("-")]
    solution = "--solution" in flags
    verbose = "-v" in flags or "--verbose" in flags
    if "--inner" in flags:
        return run_inner(Path(args[0]), solution, verbose)
    if "--list" in flags or (not args and "--all" not in flags):
        print(__doc__)
        print("Projects:")
        for d in projects():
            print("  %-22s %s" % (d.name, title_of(d)))
        return 0
    targets = projects() if "--all" in flags else [find_project(a) for a in args]
    if None in targets:
        print("No project matches %s. Try: python3 check.py --list" % args)
        return 2
    codes = []
    for d in targets:
        cmd = [sys.executable, str(Path(__file__).resolve()), str(d), "--inner"]
        if solution:
            cmd.append("--solution")
        if verbose:
            cmd.append("-v")
        codes.append((d.name, subprocess.call(cmd)))
    if len(codes) > 1:
        print("\nSummary:")
        for name, code in codes:
            print("  %-22s %s" % (name, "all tasks pass" if code == 0 else "not finished" if code == 1 else "could not run"))
    return max(c for _n, c in codes)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
