"""Text for Module 12 and later: a generator of warehouse robot commands, and a checker for them.

    robot_commands(n, seed)   n command lines, such as "bring the red crate to dock 2 then stop"
    is_valid(line)            True if a line follows the command grammar exactly
    split_lines(text, frac)   split a corpus into training and validation text by whole lines
"""
import random
import re

COLORS = ("red", "blue", "green", "yellow")
ITEMS = ("box", "crate", "bin", "parcel")
SHELVES = ("1", "2", "3", "4", "5")
DOCKS = ("1", "2", "3")


def _action(rng):
    k = rng.random()
    c, it = rng.choice(COLORS), rng.choice(ITEMS)
    if k < 0.22:
        return "go to shelf " + rng.choice(SHELVES)
    if k < 0.40:
        return "pick up the %s %s" % (c, it)
    if k < 0.56:
        return "bring the %s %s to dock %s" % (c, it, rng.choice(DOCKS))
    if k < 0.70:
        return "put the %s %s on shelf %s" % (c, it, rng.choice(SHELVES))
    if k < 0.80:
        return "turn " + rng.choice(("left", "right"))
    if k < 0.88:
        return "go to dock " + rng.choice(DOCKS)
    if k < 0.94:
        return "charge the battery"
    return "stop"


def robot_commands(n=2000, seed=0):
    """n lines of commands: one action, or two or three joined by 'and' or 'then'."""
    rng = random.Random(seed)
    lines = []
    for _ in range(n):
        k = 1 + (rng.random() < 0.55) + (rng.random() < 0.2)
        acts = [_action(rng) for _ in range(k)]
        line = acts[0]
        for a in acts[1:]:
            line += rng.choice((" and ", " then ")) + a
        lines.append(line)
    return lines


_C, _I = "(?:%s)" % "|".join(COLORS), "(?:%s)" % "|".join(ITEMS)
_S, _D = "[1-5]", "[1-3]"
_ACT = ("(?:go to shelf {S}|pick up the {C} {I}|bring the {C} {I} to dock {D}|put the {C} {I} on shelf {S}"
        "|turn (?:left|right)|go to dock {D}|charge the battery|stop)").format(S=_S, D=_D, C=_C, I=_I)
_LINE = re.compile("^%s(?: (?:and|then) %s)*$" % (_ACT, _ACT))


def is_valid(line):
    """True if the line is one or more grammatical commands joined by 'and' or 'then'."""
    return bool(_LINE.match(line.strip()))


def split_lines(lines, frac=0.9):
    """Return (train_text, val_text): the first frac of the lines, then the rest, each line ending in a newline."""
    k = int(len(lines) * frac)
    return "".join(l + "\n" for l in lines[:k]), "".join(l + "\n" for l in lines[k:])
