"""Tidy the PDF bookmarks that Chrome writes.

Chrome builds bookmark titles from the rendered text of each heading, and now and then it loses
the space at a line break ("retrievaland") or repeats the text ("GlossaryGlossary"). This puts
back the real heading text from print.html.

If pikepdf is installed it also packs the file into compressed object streams, which roughly
halves its size (Chrome writes thousands of small uncompressed objects for a tagged PDF).

Usage: python3 tools/fix_outline.py [out/print.html] [out/course.pdf]   (needs pypdf)
"""
import html
import re
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, TextStringObject

ROOT = Path(__file__).resolve().parent.parent
src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "print.html"
pdf = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "out" / "course.pdf"


def squash(s):
    return re.sub(r"\s+", "", s)


headings = {}
for m in re.finditer(r"<h[1-6][^>]*>(.*?)</h[1-6]>", src.read_text(encoding="utf-8"), re.S):
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).split())
    if text:
        headings.setdefault(squash(text), text)

writer = PdfWriter(clone_from=PdfReader(str(pdf)))
fixed = total = 0
node = writer._root_object.get("/Outlines")
stack = [node.get_object()["/First"]] if node and "/First" in node.get_object() else []
while stack:
    item = stack.pop().get_object()
    total += 1
    title = str(item.get("/Title", ""))
    key = squash(title)
    half = key[: len(key) // 2]
    if len(key) % 2 == 0 and key == half * 2 and half in headings:
        key = half
    good = headings.get(key)
    if good and good != title:
        item[NameObject("/Title")] = TextStringObject(good)
        fixed += 1
    if "/Next" in item:
        stack.append(item["/Next"])
    if "/First" in item:
        stack.append(item["/First"])

with open(pdf, "wb") as f:
    writer.write(f)
note = ""
try:
    import pikepdf
    before = pdf.stat().st_size
    with pikepdf.open(pdf, allow_overwriting_input=True) as p:
        p.save(pdf, object_stream_mode=pikepdf.ObjectStreamMode.generate, compress_streams=True, recompress_flate=True)
    note = f"; packed {before / 1e6:.1f} MB -> {pdf.stat().st_size / 1e6:.1f} MB"
except ImportError:
    pass
print(f"Bookmarks: {total}, fixed {fixed}{note}")
