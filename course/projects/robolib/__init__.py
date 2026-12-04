"""robolib: small shared helpers for the Build a Robot Brain projects.

Everything here uses only the Python standard library, so it works offline.
"""
import sys
from pathlib import Path

__all__ = ["use_project"]


def use_project(demo_file):
    """Put the right code first on sys.path for a project demo.

    Your own files come first, or the reference solution's files when the
    demo is run with --solution. Returns True in solution mode.
    """
    here = Path(demo_file).resolve().parent
    root = here.parent
    paths = [str(here), str(root)]
    solution = "--solution" in sys.argv
    if solution:
        paths.insert(0, str(here / "solution"))
    for p in reversed(paths):
        while p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
    return solution
