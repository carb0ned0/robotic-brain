#!/usr/bin/env python3
"""Build "Build a Robot Brain" into one offline HTML file plus a print version.

Usage:
  python3 build.py              # build out/course.html and out/print.html
  python3 build.py --check      # also run every lesson Python snippet and compare outputs
  python3 build.py --fill m02   # fill empty ```output blocks in content/m02.md from real runs
  python3 build.py --refill m02 # regenerate every ```output block in content/m02.md

Content format (content/<unit>.md):
  ## Lesson title {#m01-l1}        starts a lesson (ids must match syllabus.json)
  ```python / ```output            code, and the output the previous block must print
  ```{.python .norun}              shown but not executed;  .raises = must raise
  ```{.output .nocheck}            output shown but not compared
  ```quiz / ```cards / ```lab id / ```fig name   custom blocks (see parse_quiz etc.)
  ::: tip / warn / career / try / deeper / build   callout boxes (pandoc fenced divs)
"""
import base64
import datetime
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
SHELL = ROOT / "shell"
LABS = ROOT / "labs"
VENDOR = ROOT / "vendor"
OUT = ROOT / "out"
COURSE_DIR = Path(os.environ.get("COURSE_DIR", ROOT.parent / "course")).resolve()
PROJECTS = COURSE_DIR / "projects"
SHOTS = ROOT / "shots"

FENCE_RE = re.compile(r"^(`{3,})\s*(.*?)\s*$")
LESSON_RE = re.compile(r"^## (.+?)\s*\{#([a-z0-9-]+)\}\s*$")


def pandoc(md: str) -> str:
    proc = subprocess.run(
        ["pandoc", "-f", "markdown+smart", "-t", "html5", "--mathml", "--wrap=none"],
        input=md.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        raise RuntimeError("pandoc failed: " + proc.stderr.decode("utf-8", "replace"))
    out = proc.stdout.decode("utf-8")
    # remove per-line anchors and ids pandoc adds to highlighted code (they clash with hash routing)
    out = re.sub(r'<a href="#cb\d+-\d+" aria-hidden="true" tabindex="-1"></a>', "", out)
    out = re.sub(r'\s+id="cb\d+(-\d+)?"', "", out)
    return out


def pandoc_batch(strings):
    """Convert many small markdown strings with one pandoc call. Returns list of HTML strings."""
    if not strings:
        return []
    parts = []
    for i, s in enumerate(strings):
        parts.append(f"QQSEP{i}QQ\n\n{s.strip()}\n\n")
    out = pandoc("".join(parts))
    pieces = re.split(r"<p>QQSEP(\d+)QQ</p>", out)
    result = [""] * len(strings)
    # pieces: [before, idx, html, idx, html, ...]
    for j in range(1, len(pieces), 2):
        idx = int(pieces[j])
        h = pieces[j + 1].strip()
        m = re.fullmatch(r"<p>(.*)</p>", h, flags=re.S)
        if m and "<p>" not in m.group(1):
            h = m.group(1)
        result[idx] = h
    return result


def parse_info(info: str):
    """Return (lang, classes, rest) for a fence info string like 'python', '{.python .norun}', 'lab pid'."""
    info = info.strip()
    if info.startswith("{"):
        classes = re.findall(r"\.([\w-]+)", info)
        lang = classes[0] if classes else ""
        return lang, set(classes[1:]), ""
    bits = info.split(None, 1)
    lang = bits[0] if bits else ""
    rest = bits[1] if len(bits) > 1 else ""
    return lang, set(), rest


def split_blocks(md: str):
    """Yield ('text', str) and ('fence', fence, info, body) segments."""
    lines = md.split("\n")
    i = 0
    buf = []
    while i < len(lines):
        m = FENCE_RE.match(lines[i])
        if m:
            fence = m.group(1)
            info = m.group(2)
            body = []
            j = i + 1
            while j < len(lines) and not re.match(r"^" + fence + r"`*\s*$", lines[j]):
                body.append(lines[j])
                j += 1
            if buf:
                yield ("text", "\n".join(buf))
                buf = []
            yield ("fence", fence, info, "\n".join(body))
            i = j + 1
            continue
        buf.append(lines[i])
        i += 1
    if buf:
        yield ("text", "\n".join(buf))


def parse_quiz(body: str):
    """Quiz format:
    Q: question text (markdown)
    | code line (optional, python)
    - wrong option
    * correct option
    > explanation (markdown, may span several '>' lines)
    Blank line between questions."""
    qs = []
    cur = None
    for raw in body.split("\n"):
        line = raw.rstrip()
        if line.startswith("Q:"):
            cur = {"q": line[2:].strip(), "code": [], "opts": [], "answer": None, "why": []}
            qs.append(cur)
        elif cur is None or not line.strip():
            continue
        elif line.startswith("| ") or line == "|":
            cur["code"].append(line[2:])
        elif line.startswith("- ") or line.startswith("* "):
            if line.startswith("* "):
                cur["answer"] = len(cur["opts"])
            cur["opts"].append(line[2:].strip())
        elif line.startswith(">"):
            cur["why"].append(line[1:].strip())
        else:
            # continuation of question text
            if cur["opts"]:
                cur["opts"][-1] += " " + line.strip()
            else:
                cur["q"] += " " + line.strip()
    for q in qs:
        if q["answer"] is None:
            raise ValueError("quiz question without correct option: " + q["q"])
    return qs


def parse_cards(body: str):
    cards = []
    for line in body.split("\n"):
        if "::" in line:
            f, b = line.split("::", 1)
            cards.append((f.strip(), b.strip()))
    return cards


class Lesson:
    def __init__(self, lid, title, unit):
        self.id = lid
        self.title = title
        self.unit = unit
        self.md = ""
        self.html = ""
        self.print_html = ""
        self.snippets = []  # list of dicts {code, expect, nocheck, raises}
        self.cards = []
        self.quiz = []
        self.labs = []
        self.words = 0


def render_lesson(lesson: Lesson):
    segments = list(split_blocks(lesson.md))
    md_parts = []
    customs = []  # (placeholder, kind, data)
    batch = []  # markdown strings to convert in one go

    def add_batch(s):
        batch.append(s)
        return len(batch) - 1

    last_python = None
    for seg in segments:
        if seg[0] == "text":
            md_parts.append(seg[1])
            if seg[1].strip():
                last_python = None
            continue
        _, fence, info, body = seg
        lang, classes, rest = parse_info(info)
        if lang == "quiz":
            qs = parse_quiz(body)
            for q in qs:
                qmd = q["q"]
                if q["code"]:
                    qmd += "\n\n```python\n" + "\n".join(q["code"]) + "\n```"
                q["qi"] = add_batch(qmd)
                q["oi"] = [add_batch(o) for o in q["opts"]]
                q["wi"] = add_batch(" ".join(q["why"]) or " ")
            ph = f"XXBLOCK{len(customs):04d}XX"
            customs.append((ph, "quiz", qs))
            lesson.quiz.extend(qs)
            md_parts.append("\n" + ph + "\n")
        elif lang == "cards":
            cs = parse_cards(body)
            data = [(add_batch(f), add_batch(b)) for f, b in cs]
            ph = f"XXBLOCK{len(customs):04d}XX"
            customs.append((ph, "cards", data))
            md_parts.append("\n" + ph + "\n")
        elif lang == "lab":
            lab_id = rest.split()[0]
            cap = body.strip()
            ph = f"XXBLOCK{len(customs):04d}XX"
            customs.append((ph, "lab", (lab_id, add_batch(cap) if cap else None)))
            lesson.labs.append(lab_id)
            md_parts.append("\n" + ph + "\n")
        elif lang == "fig":
            name = rest.split()[0]
            cap = body.strip()
            ph = f"XXBLOCK{len(customs):04d}XX"
            customs.append((ph, "fig", (name, add_batch(cap) if cap else None)))
            md_parts.append("\n" + ph + "\n")
        else:
            if lang == "python" and "norun" not in classes:
                # Runnable snippet: tag it so the app can add Run / Edit buttons (same list --check runs).
                md_parts.append(f"{fence}{{.python .snip" + "".join(f" .{c}" for c in classes) + f"}}\n{body}\n{fence}")
            else:
                md_parts.append(f"{fence}{info}\n{body}\n{fence}")
            if lang == "python" and "norun" not in classes:
                last_python = {"code": body, "expect": None, "nocheck": False, "raises": "raises" in classes}
                lesson.snippets.append(last_python)
            elif lang == "output" and last_python is not None and last_python["expect"] is None:
                last_python["expect"] = body
                last_python["nocheck"] = "nocheck" in classes
                last_python = None
            else:
                last_python = None

    main_html = pandoc("\n".join(md_parts))
    bh = pandoc_batch(batch)
    lesson.words = len(re.sub(r"<[^>]+>", " ", main_html).split())

    web_html = main_html
    prn_html = main_html
    answers_print = []
    card_idx = 0
    for ph, kind, data in customs:
        if kind == "quiz":
            web = [f'<section class="quiz" data-quiz="{lesson.id}"><h3>Check yourself</h3>'
                   f'<p class="quiz-score" aria-live="polite"></p>']
            prn = ['<section class="quiz"><h3>Check yourself</h3><ol class="pq">']
            for qn, q in enumerate(data):
                web.append(f'<div class="q" data-q="{qn}" data-answer="{q["answer"]}">'
                           f'<div class="q-text">{bh[q["qi"]]}</div><div class="q-opts">')
                prn.append(f'<li><div class="q-text">{bh[q["qi"]]}</div><ol class="po" type="A">')
                for oi, idx in enumerate(q["oi"]):
                    web.append(f'<button type="button" class="opt" data-i="{oi}"><span class="opt-k">'
                               f'{"ABCDEFG"[oi]}</span><span class="opt-t">{bh[idx]}</span></button>')
                    prn.append(f"<li>{bh[idx]}</li>")
                web.append(f'</div><div class="q-why" hidden>{bh[q["wi"]]}</div></div>')
                prn.append("</ol></li>")
                answers_print.append((len(answers_print) + 1, "ABCDEFG"[q["answer"]], bh[q["wi"]]))
            web.append("</section>")
            prn.append("</ol></section>")
            web_s, prn_s = "".join(web), "".join(prn)
        elif kind == "cards":
            items_w, items_p = [], []
            for fi, bi in data:
                cid = f"{lesson.id}-c{card_idx}"
                card_idx += 1
                lesson.cards.append({"id": cid, "l": lesson.id, "f": bh[fi], "b": bh[bi]})
                items_w.append(f'<li><div class="cf">{bh[fi]}</div><div class="cb">{bh[bi]}</div></li>')
                items_p.append(f'<tr><td>{bh[fi]}</td><td>{bh[bi]}</td></tr>')
            web_s = (f'<details class="cards"><summary>Flashcards in this lesson ({len(data)})</summary>'
                     f'<ul>{"".join(items_w)}</ul><p><a class="btn ghost" href="#review">Review flashcards</a></p></details>')
            prn_s = (f'<section class="pcards"><h3>Flashcards</h3><table><tbody>{"".join(items_p)}</tbody></table></section>')
        elif kind == "lab":
            lab_id, ci = data
            cap = bh[ci] if ci is not None else ""
            web_s = f'<div class="lab" data-lab="{lab_id}">' + (f'<div class="lab-cap">{cap}</div>' if cap else "") + "</div>"
            shot = SHOTS / f"{lab_id}.png"
            img = ""
            if shot.exists():
                img = f'<img src="data:image/png;base64,{base64.b64encode(shot.read_bytes()).decode()}" alt="">'
            prn_s = (f'<figure class="plab">{img}<figcaption><strong>Interactive lab:</strong> open this lesson in '
                     f'course.html to use it. {cap}</figcaption></figure>')
        elif kind == "fig":
            name, ci = data
            svg_path = CONTENT / "fig" / f"{name}.svg"
            svg = svg_path.read_text("utf-8") if svg_path.exists() else f"<p>[missing figure {name}]</p>"
            svg = re.sub(r"<\?xml[^>]*>", "", svg).strip()
            cap = bh[ci] if ci is not None else ""
            web_s = prn_s = (f'<figure class="fig"><div class="fig-art">{svg}</div>'
                             + (f"<figcaption>{cap}</figcaption>" if cap else "") + "</figure>")
        else:
            continue
        web_html = web_html.replace(f"<p>{ph}</p>", web_s)
        prn_html = prn_html.replace(f"<p>{ph}</p>", prn_s)

    if answers_print:
        rows = "".join(f"<li><strong>{n}. {k}</strong> {w}</li>" for n, k, w in answers_print)
        prn_html += f'<section class="panswers"><h3>Answers</h3><ul>{rows}</ul></section>'
    lesson.html = web_html
    lesson.print_html = prn_html


def unit_files(uid):
    """A unit's content: content/<uid>.md, or every .md file in content/<uid>/ in name order."""
    single = CONTENT / f"{uid}.md"
    if single.exists():
        return [single]
    folder = CONTENT / uid
    return sorted(folder.glob("*.md")) if folder.is_dir() else []


def load_units(syl):
    units = {}
    for u in syl["units"]:
        files = unit_files(u["id"])
        path = files[0] if files else CONTENT / f"{u['id']}.md"
        lessons = {}
        if files:
            text = "\n".join(f.read_text("utf-8") for f in files)
            cur = None
            for line in text.split("\n"):
                m = LESSON_RE.match(line)
                if m:
                    cur = Lesson(m.group(2), m.group(1), u["id"])
                    lessons[cur.id] = cur
                    continue
                if cur is not None:
                    cur.md += line + "\n"
        known = {l["id"] for l in u["lessons"]}
        for lid in lessons:
            if lid not in known:
                raise ValueError(f"{path.name}: lesson id {lid} not in syllabus")
        units[u["id"]] = lessons
    return units


def load_intros():
    text = (CONTENT / "intros.md").read_text("utf-8")
    intros = {}
    cur = None
    for line in text.split("\n"):
        m = re.match(r"^## ([a-z0-9]+)\s*$", line)
        if m:
            cur = m.group(1)
            intros[cur] = ""
            continue
        if cur:
            intros[cur] += line + "\n"
    return {k: pandoc(v) for k, v in intros.items()}


def load_cheats():
    """content/cheatsheets.md: one sheet per "## Title {#cs-id}" section. Returns [{id, title, html}]."""
    path = CONTENT / "cheatsheets.md"
    if not path.exists():
        return []
    sheets, cur = [], None
    for line in path.read_text("utf-8").split("\n"):
        m = re.match(r"^## (.+?) \{#(cs-[a-z0-9-]+)\}\s*$", line)
        if m:
            cur = {"id": m.group(2), "title": m.group(1), "md": ""}
            sheets.append(cur)
        elif cur is not None:
            cur["md"] += line + "\n"
    for sh, h in zip(sheets, pandoc_batch([sh["md"] for sh in sheets])):
        sh["html"] = h
        del sh["md"]
    return sheets


def load_glossary():
    path = CONTENT / "glossary.md"
    items = []
    if not path.exists():
        return items
    raw = []
    for line in path.read_text("utf-8").split("\n"):
        if line.startswith("#"):
            continue
        if line.count("::") >= 2:
            term, unit, definition = [x.strip() for x in line.split("::", 2)]
            raw.append((term, unit, definition))
    conv = pandoc_batch([d for _, _, d in raw])
    for (term, unit, _), h in zip(raw, conv):
        items.append({"t": term, "u": unit, "d": h})
    items.sort(key=lambda x: x["t"].lower())
    return items


def load_projects(syl):
    projs = {}
    for p in syl["projects"]:
        readme = PROJECTS / p["dir"] / "README.md"
        if readme.exists():
            projs[p["id"]] = pandoc(readme.read_text("utf-8"))
    return projs


RUNNER = r'''
import sys, io, json, traceback, contextlib
data = json.loads(sys.stdin.read())
ns = {"__name__": "__main__"}
res = []
for i, b in enumerate(data):
    buf = io.StringIO()
    err = None
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(b["code"], "<block %d>" % (i + 1), "exec"), ns)
    except BaseException:
        err = traceback.format_exc(limit=4)
    res.append({"out": buf.getvalue(), "err": err})
sys.stdout.write(json.dumps(res))
'''


def run_snippets(snippets, label):
    """Run a lesson's snippets in order in one namespace (in a temp dir). Returns a list of
    {out, err} dicts, or None if the runner itself failed."""
    with tempfile.TemporaryDirectory() as td:
        try:
            proc = subprocess.run([sys.executable, "-c", RUNNER], input=json.dumps(snippets).encode(),
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=td, timeout=180)
        except subprocess.TimeoutExpired:
            print(f"  [FAIL] {label}: snippets timed out")
            return None
    try:
        return json.loads(proc.stdout.decode())
    except Exception:
        print(f"  [FAIL] {label}: runner crashed\n{proc.stderr.decode()[-2000:]}")
        return None


def check_snippets(units):
    problems = 0
    total = 0
    for uid, lessons in units.items():
        for lesson in lessons.values():
            if not lesson.snippets:
                continue
            total += len(lesson.snippets)
            res = run_snippets(lesson.snippets, lesson.id)
            if res is None:
                problems += 1
                continue
            for n, (snip, r) in enumerate(zip(lesson.snippets, res), 1):
                if snip["raises"]:
                    if not r["err"]:
                        print(f"  [FAIL] {lesson.id} block {n}: expected an exception, got none")
                        problems += 1
                    continue
                if r["err"]:
                    print(f"  [FAIL] {lesson.id} block {n}: raised\n{r['err']}\n--- code ---\n{snip['code']}")
                    problems += 1
                    continue
                if snip["expect"] is not None and not snip["nocheck"]:
                    norm = lambda s: "\n".join(l.rstrip() for l in s.strip("\n").split("\n")).strip()
                    if norm(r["out"]) != norm(snip["expect"]):
                        print(f"  [FAIL] {lesson.id} block {n}: output differs\n--- expected ---\n{snip['expect']}\n"
                              f"--- got ---\n{r['out']}")
                        problems += 1
    print(f"Snippets: {total} checked, {problems} problem(s)")
    return problems


REFILL = "--refill" in sys.argv


def fill_outputs(unit_ids):
    """Fill every empty, plain ```output block with the real output of the python block before it."""
    for path in [f for uid in unit_ids for f in unit_files(uid)]:
        uid = path.stem if path.parent == CONTENT else f"{path.parent.name}/{path.name}"
        lines = path.read_text("utf-8").split("\n")
        starts = [i for i, l in enumerate(lines) if LESSON_RE.match(l)]
        edits = []
        for a, b in zip(starts, starts[1:] + [len(lines)]):
            snippets, last, i = [], None, a + 1
            while i < b:
                m = FENCE_RE.match(lines[i])
                if m:
                    fence, info = m.group(1), m.group(2)
                    j = i + 1
                    while j < b and not re.match(r"^" + fence + r"`*\s*$", lines[j]):
                        j += 1
                    lang, classes, _rest = parse_info(info)
                    if lang == "python" and "norun" not in classes:
                        last = {"code": "\n".join(lines[i + 1:j]), "raises": "raises" in classes, "blk": None}
                        snippets.append(last)
                    elif lang == "output" and last is not None:
                        if not classes and (REFILL or not any(x.strip() for x in lines[i + 1:j])):
                            last["blk"] = (i, j)
                        last = None
                    else:
                        last = None
                    i = j + 1
                    continue
                if lines[i].strip():
                    last = None
                i += 1
            if not any(sn["blk"] for sn in snippets):
                continue
            label = LESSON_RE.match(lines[a]).group(2)
            res = run_snippets([{"code": sn["code"]} for sn in snippets], label) or []
            for n, (sn, r) in enumerate(zip(snippets, res), 1):
                if not sn["blk"]:
                    continue
                if r["err"]:
                    print(f"  [FAIL] {label} block {n} raised, output not filled:\n{r['err']}")
                    continue
                body = [l.rstrip() for l in r["out"].rstrip("\n").split("\n")]
                edits.append((sn["blk"][0], sn["blk"][1], body))
        for o, c, body in sorted(edits, reverse=True):
            lines[o + 1:c] = body
        path.write_text("\n".join(lines), "utf-8")
        print(f"{uid}: filled {len(edits)} output block(s)")


def unit_label(u):
    return f"Module {u['num']}" if u["id"].startswith("m") else ("Capstone" if u["id"] == "cap" else "Career")


def font_css():
    css = []
    for w in (600, 700):
        f = VENDOR / f"barlow-semi-condensed-latin-{w}-normal.woff2"
        if f.exists():
            b64 = base64.b64encode(f.read_bytes()).decode()
            css.append("@font-face{font-family:'Barlow Semi Condensed';font-style:normal;font-weight:%d;"
                       "font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2')}" % (w, b64))
    m = VENDOR / "stix-two-math-sub.woff2"
    if m.exists():
        css.append("@font-face{font-family:'STIX Two Math';font-style:normal;font-weight:400;"
                   "src:url(data:font/woff2;base64,%s) format('woff2')}" % base64.b64encode(m.read_bytes()).decode())
    return "\n".join(css)


SITE_URL = "https://carb0ned0.github.io/robotic-brain/"
ICONS = ROOT / "icons"
PYODIDE = VENDOR / "pyodide"
PY_FILES = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]


def project_bundle():
    """Every text file of the course projects (not caches or demo output), as {relative path: text}."""
    files = {}
    for p in sorted(PROJECTS.rglob("*")):
        rel = p.relative_to(PROJECTS)
        if p.is_dir() or "__pycache__" in rel.parts or "out" in rel.parts or p.suffix == ".pyc":
            continue
        files[rel.as_posix()] = p.read_text("utf-8")
    return files


def favicon_link():
    svg = (ICONS / "icon.svg").read_text("utf-8").strip()
    return '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,%s">' % base64.b64encode(svg.encode()).decode()


def theme_meta():
    return ('<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">\n'
            '<meta name="theme-color" content="#151311" media="(prefers-color-scheme: dark)">')


def manifest(syl):
    return {
        "id": "./", "name": syl["course"]["title"], "short_name": "Robot Brain",
        "description": syl["course"]["subtitle"] + " Lessons, labs, Python and projects that work offline.",
        "start_url": "./", "scope": "./", "display": "standalone", "display_override": ["standalone", "minimal-ui"],
        "orientation": "any", "background_color": "#151311", "theme_color": "#ff5a1f",
        "categories": ["education", "productivity"], "lang": "en", "dir": "ltr",
        "icons": [
            {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
            {"src": "icons/mono-512.png", "sizes": "512x512", "type": "image/png", "purpose": "monochrome"},
            {"src": "icons/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"},
        ],
        "screenshots": [s for s in [
            {"src": "icons/screen-narrow.png", "sizes": "780x1688", "type": "image/png", "form_factor": "narrow", "label": "A lesson with runnable Python"},
            {"src": "icons/screen-wide.png", "sizes": "2560x1600", "type": "image/png", "form_factor": "wide", "label": "A project workspace with tests"},
        ] if (ICONS / "png" / s["src"].split("/")[-1]).exists()],
        "shortcuts": [
            {"name": "Continue learning", "url": "./#home", "icons": [{"src": "icons/icon-192.png", "sizes": "192x192"}]},
            {"name": "Python playground", "url": "./#play", "icons": [{"src": "icons/icon-192.png", "sizes": "192x192"}]},
            {"name": "Flashcard review", "url": "./#review", "icons": [{"src": "icons/icon-192.png", "sizes": "192x192"}]},
        ],
    }


def write_site(page_site, syl):
    """out/site: the installable web app (GitHub Pages serves this folder)."""
    import hashlib
    import shutil
    site = OUT / "site"
    if site.exists():
        shutil.rmtree(site)
    (site / "icons").mkdir(parents=True)
    (site / "py").mkdir()
    pngs = ICONS / "png"
    if not (pngs / "icon-512.png").exists():
        subprocess.run(["node", str(ROOT / "tools" / "icons.js"), str(pngs)], check=True)
    for f in pngs.glob("*.png"):
        shutil.copy2(f, site / "icons" / f.name)
    shutil.copy2(ICONS / "icon.svg", site / "icons" / "icon.svg")
    for f in PY_FILES:
        shutil.copy2(PYODIDE / f, site / "py" / f)
    (site / "index.html").write_text(page_site, "utf-8")
    (site / "projects.json").write_text(json.dumps(project_bundle(), ensure_ascii=False, separators=(",", ":")), "utf-8")
    shutil.copy2(SHELL / "pyworker.js", site / "pyworker.js")
    (site / "manifest.webmanifest").write_text(json.dumps(manifest(syl), indent=1), "utf-8")
    shell_files = ["index.html", "manifest.webmanifest", "pyworker.js", "projects.json", "icons/icon.svg",
                   "icons/icon-192.png", "icons/icon-512.png", "icons/maskable-512.png", "icons/apple-touch-icon.png"]
    h = hashlib.sha256()
    for f in shell_files:
        h.update((site / f).read_bytes())
    sw = ((SHELL / "sw.js").read_text("utf-8")
          .replace("{{VERSION}}", h.hexdigest()[:12])
          .replace("{{PRECACHE}}", json.dumps(["./"] + ["./" + f for f in shell_files])))
    (site / "sw.js").write_text(sw, "utf-8")
    (site / ".nojekyll").write_text("", "utf-8")
    return site


def main():
    if "--fill" in sys.argv or "--refill" in sys.argv:
        fill_outputs([a for a in sys.argv[1:] if not a.startswith("--")])
        return
    check = "--check" in sys.argv
    syl = json.loads((CONTENT / "syllabus.json").read_text("utf-8"))
    units = load_units(syl)
    intros = load_intros()
    projects_html = load_projects(syl)
    glossary = load_glossary()
    cheats = load_cheats()

    all_cards = []
    templates = []
    print_parts = []
    lesson_meta = {}
    total_words = 0
    for u in syl["units"]:
        lessons = units[u["id"]]
        for l in u["lessons"]:
            les = lessons.get(l["id"])
            if les:
                render_lesson(les)
                total_words += les.words
                all_cards.extend(les.cards)
                templates.append(f'<template id="t-{les.id}">{les.html}</template>')
                lesson_meta[les.id] = {"q": len(les.quiz), "c": len(les.cards), "labs": les.labs, "w": les.words}
        if u["id"] in intros:
            templates.append(f'<template id="t-intro-{u["id"]}">{intros[u["id"]]}</template>')
    for pid, h in projects_html.items():
        templates.append(f'<template id="t-proj-{pid}">{h}</template>')
    for sh in cheats:
        templates.append(f'<template id="t-{sh["id"]}">{sh["html"]}</template>')

    if check:
        problems = check_snippets(units)
        if problems:
            print("Snippet check FAILED")
            sys.exit(1)

    labs_present = sorted(p.stem for p in LABS.glob("*.js") if not p.stem.startswith("_"))
    data = {
        "course": syl["course"], "parts": syl["parts"], "units": syl["units"],
        "labs": syl["labs"], "projects": syl["projects"],
        "avail": lesson_meta, "labsReady": labs_present,
        "projReady": sorted(projects_html.keys()),
        "cards": all_cards, "glossary": glossary,
        "cheats": [[sh["id"], sh["title"]] for sh in cheats],
        "built": datetime.date.today().isoformat(),
        "site": SITE_URL,
        "pyver": json.loads((PYODIDE / "package.json").read_text("utf-8"))["version"],
        "pyfiles": [[f, (PYODIDE / f).stat().st_size] for f in PY_FILES],
    }
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    labs_js = ""
    kit = LABS / "_kit.js"
    if kit.exists():
        labs_js += kit.read_text("utf-8") + "\n"
    for name in labs_present:
        labs_js += (LABS / f"{name}.js").read_text("utf-8") + "\n"

    app_js = (SHELL / "app.js").read_text("utf-8").replace("/*@ENV@*/", (SHELL / "env.js").read_text("utf-8"))
    editor_js = (VENDOR / "cm6.js").read_text("utf-8").replace("</script", "<\\/script")
    tpl = (SHELL / "template.html").read_text("utf-8")
    page = (tpl.replace("{{TITLE}}", html.escape(syl["course"]["title"]))
               .replace("{{FONT_CSS}}", font_css())
               .replace("{{CSS}}", (SHELL / "app.css").read_text("utf-8"))
               .replace("{{TEMPLATES}}", "\n".join(templates))
               .replace("{{DATA}}", data_json)
               .replace("{{LABS_JS}}", labs_js.replace("</script", "<\\/script"))
               .replace("{{EDITOR_JS}}", editor_js)
               .replace("{{APP_JS}}", app_js))
    head_common = theme_meta() + "\n" + favicon_link()
    page_file = page.replace("{{HEAD}}", head_common)
    page_site = page.replace("{{HEAD}}", head_common + "\n" +
                             '<link rel="manifest" href="manifest.webmanifest">\n'
                             '<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">\n'
                             '<meta name="apple-mobile-web-app-capable" content="yes">\n'
                             '<meta name="mobile-web-app-capable" content="yes">\n'
                             '<meta name="apple-mobile-web-app-title" content="Robot Brain">\n'
                             '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n'
                             '<script>window.BRB_SITE = true;</script>')
    OUT.mkdir(exist_ok=True)
    (OUT / "course.html").write_text(page_file, "utf-8")
    page = page_file
    site_dir = write_site(page_site, syl)

    # ---------- print version ----------
    toc = []
    body = []
    part_title = {p["id"]: p for p in syl["parts"]}
    for u in syl["units"]:
        lessons = units[u["id"]]
        p = part_title[u["part"]]
        label = f"Module {u['num']}" if u["id"].startswith("m") else ("Capstone" if u["id"] == "cap" else "Career")
        toc.append(f'<li><a href="#u-{u["id"]}"><strong>{label}: {html.escape(u["title"])}</strong></a><ul>' +
                   "".join((f'<li><a href="#l-{l["id"]}">{html.escape(l["title"])}</a></li>' if l["id"] in lessons
                            else f'<li>{html.escape(l["title"])} <em>(next update)</em></li>')
                           for l in u["lessons"]) + "</ul></li>")
        body.append(f'<section class="punit" id="u-{u["id"]}"><p class="pkick">Part {p["num"]}: {html.escape(p["title"])} · {u["week"]}</p>'
                    f'<h1>{label}: {html.escape(u["title"])}</h1>{intros.get(u["id"], "")}</section>')
        for i, l in enumerate(u["lessons"], 1):
            les = lessons.get(l["id"])
            if not les:
                continue
            body.append(f'<section class="plesson" id="l-{les.id}"><p class="pkick">{label} · Lesson {i} of {len(u["lessons"])} · about {l["min"]} min</p>'
                        f'<h2 class="ltitle">{html.escape(les.title)}</h2>{les.print_html}</section>')
    appendix = []
    for p in syl["projects"]:
        if p["id"] in projects_html:
            appendix.append(f'<section class="pproj"><p class="pkick">Project {int(p["id"][1:])} · about {p["hours"]} h</p>'
                            f'{projects_html[p["id"]]}</section>')
    cs = ""
    if cheats:
        cs = '<section class="pcheats"><h1>Cheat sheets</h1>' + "".join(
            f'<section class="pcheat"><h2>{html.escape(sh["title"])}</h2>{sh["html"]}</section>' for sh in cheats) + "</section>"
    gl = ""
    if glossary:
        gl = '<section class="pgloss"><h1>Glossary</h1><dl>' + "".join(
            f"<dt>{html.escape(g['t'])}</dt><dd>{g['d']}</dd>" for g in glossary) + "</dl></section>"
    ptpl = (SHELL / "print.html").read_text("utf-8")
    ppage = (ptpl.replace("{{TITLE}}", html.escape(syl["course"]["title"]))
                 .replace("{{SUBTITLE}}", html.escape(syl["course"]["subtitle"]))
                 .replace("{{VERSION}}", html.escape(syl["course"]["version"]))
                 .replace("{{DATE}}", datetime.date.today().strftime("%d %B %Y"))
                 .replace("{{FONT_CSS}}", font_css())
                 .replace("{{TOC}}", "<ol class='ptoc'>" + "".join(toc) + "</ol>")
                 .replace("{{BODY}}", "\n".join(body))
                 .replace("{{APPENDIX}}", "\n".join(appendix))
                 .replace("{{GLOSSARY}}", cs + gl))
    (OUT / "print.html").write_text(ppage, "utf-8")

    # ---------- generated text files in the course folder ----------
    unit_by = {u["id"]: u for u in syl["units"]}
    rows = []
    for p in syl["projects"]:
        here = (PROJECTS / p["dir"]).exists()
        rows.append(f"{int(p['id'][1:])}. **{p['title']}** ({unit_label(unit_by[p['unit']])}, about {p['hours']} h). "
                    f"{p['desc']} " + (f"Folder: `{p['dir']}/`" if here else "*Arrives in a later update.*"))
    readme = (CONTENT / "projects-readme.md").read_text("utf-8").replace("{{PROJECT_TABLE}}", "\n".join(rows))
    (PROJECTS / "README.md").write_text(readme, "utf-8")
    start = ((CONTENT / "start-here.txt").read_text("utf-8")
             .replace("{{VERSION}}", syl["course"]["version"])
             .replace("{{DATE}}", datetime.date.today().strftime("%d %B %Y"))
             .replace("{{SITE_URL}}", SITE_URL))
    (COURSE_DIR / "START-HERE.txt").write_text(start, "utf-8")

    n_lessons = sum(len(v) for v in units.values())
    print(f"Site: {site_dir} ({sum(f.stat().st_size for f in site_dir.rglob('*') if f.is_file()) // 1048576} MB)")
    print(f"Built course.html ({len(page)//1024} KB), print.html; {n_lessons} lessons, "
          f"{total_words} words, {len(all_cards)} cards, {len(projects_html)} project READMEs, labs: {labs_present}")


if __name__ == "__main__":
    main()
