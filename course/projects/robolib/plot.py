"""Tiny plotting helpers: charts as SVG inside a standalone HTML file.

No installs, no internet. Open the HTML file in any browser.

    from robolib.plot import Figure, save_html
    fig = Figure("Distance to wall", xlabel="time (s)", ylabel="metres")
    fig.line([0, 1, 2], [1.0, 0.8, 0.5], label="raw")
    save_html("out/report.html", [fig], title="My first report")

Figure methods: line, scatter, path, hline, vline, arrow, text, polygon,
circle, grid (heatmap of a 2D list), robot (a pose marker).
Use Figure(..., equal=True) for maps and robot paths, so 1 m in x looks
the same as 1 m in y.
"""
import html
import math
import webbrowser
from pathlib import Path

PALETTE = ["#ff5a1f", "#1d5bbd", "#12804a", "#a626a4", "#b35400", "#0b6f8a", "#17140f"]


def _nice_step(span, target=6):
    if span <= 0 or not math.isfinite(span):
        return 1.0
    raw = span / target
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag + 1e-12:
            return m * mag
    return 10 * mag


def _ticks(lo, hi, target=6):
    step = _nice_step(hi - lo, target)
    v = math.ceil(lo / step - 1e-9) * step
    out = []
    while v <= hi + step * 1e-9 and len(out) < 50:
        out.append(round(v, 10))
        v += step
    return out


def _fmt(v):
    if v == 0:
        return "0"
    if abs(v) >= 1e5 or abs(v) < 1e-3:
        return "%.2g" % v
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _finite(*vals):
    return all(v is not None and isinstance(v, (int, float)) and math.isfinite(v) for v in vals)


class Figure:
    """One chart. Add things to it, then pass it to save_html()."""

    def __init__(self, title="", xlabel="", ylabel="", width=760, height=420,
                 equal=False, xlim=None, ylim=None, legend=True):
        self.title, self.xlabel, self.ylabel = title, xlabel, ylabel
        self.width, self.height = width, height
        self.equal, self.xlim, self.ylim, self.legend = equal, xlim, ylim, legend
        self.items = []
        self._ci = 0

    # ---------- adding things ----------
    def _color(self, color):
        if color:
            return color
        c = PALETTE[self._ci % len(PALETTE)]
        self._ci += 1
        return c

    def line(self, xs, ys, label=None, color=None, width=2.0, dash=None):
        """A line through points (xs[i], ys[i]). None values break the line."""
        self.items.append(("line", list(xs), list(ys), label, self._color(color), width, dash))
        return self

    def path(self, points, label=None, color=None, width=2.0, dash=None):
        """A line through a list of (x, y) points, e.g. a robot's history."""
        pts = list(points)
        return self.line([p[0] for p in pts], [p[1] for p in pts], label, color, width, dash)

    def bars(self, xs, heights, width=None, label=None, color=None, base=0.0):
        """Vertical bars centred on xs[i] with the given heights, e.g. a histogram.

        width defaults to 80% of the smallest gap between neighbouring xs.
        """
        xs, hs = list(xs), list(heights)
        if width is None:
            gaps = [b - a for a, b in zip(sorted(xs), sorted(xs)[1:]) if b > a]
            width = 0.8 * min(gaps) if gaps else 0.8
        self.items.append(("bars", xs, hs, width, label, self._color(color), base))
        return self

    def scatter(self, xs, ys, label=None, color=None, r=3.0):
        self.items.append(("scatter", list(xs), list(ys), label, self._color(color), r))
        return self

    def hline(self, y, label=None, color="#7d756c", dash="6 5"):
        self.items.append(("hline", y, label, color, dash))
        return self

    def vline(self, x, label=None, color="#7d756c", dash="6 5"):
        self.items.append(("vline", x, label, color, dash))
        return self

    def arrow(self, x, y, dx, dy, color="#17140f", width=2.0):
        self.items.append(("arrow", x, y, dx, dy, color, width))
        return self

    def text(self, x, y, s, color=None, size=13):
        self.items.append(("text", x, y, str(s), color, size))
        return self

    def polygon(self, points, fill="rgba(255,90,31,0.18)", stroke="#ff5a1f", label=None):
        self.items.append(("polygon", [tuple(p) for p in points], fill, stroke, label))
        return self

    def circle(self, x, y, radius, fill="none", stroke="#17140f", width=1.5):
        self.items.append(("circle", x, y, radius, fill, stroke, width))
        return self

    def grid(self, cells, x0=0.0, y0=0.0, cell=1.0, low=0.0, high=1.0, color=(23, 20, 15)):
        """Heatmap of a 2D list cells[row][col]; row 0 is at y0 (the bottom).

        Values are shaded from transparent (low) to `color` (high).
        """
        self.items.append(("grid", [list(r) for r in cells], x0, y0, cell, low, high, color))
        return self

    def image(self, pixels, x0=0.0, y0=0.0, cell=1.0):
        """A picture: pixels[row][col] is an (r, g, b) tuple of 0-255 values, or a grey level 0-1.

        Row 0 is the TOP row, as in image files. The picture covers x0..x0+width*cell and
        y0..y0+height*cell (so with y0=0 its top edge is at y = height * cell).
        """
        self.items.append(("image", [list(r) for r in pixels], x0, y0, cell))
        return self

    def robot(self, x, y, heading_rad, size=0.3, color="#ff5a1f", label=None):
        """A triangle marker pointing along heading_rad, size in data units."""
        self.items.append(("robot", x, y, heading_rad, size, color, label))
        return self

    # ---------- layout ----------
    def _bounds(self):
        xs, ys = [], []
        for it in self.items:
            k = it[0]
            if k in ("line", "scatter"):
                for x, y in zip(it[1], it[2]):
                    if _finite(x, y):
                        xs.append(x)
                        ys.append(y)
            elif k == "bars":
                for x, h in zip(it[1], it[2]):
                    if _finite(x, h):
                        xs += [x - it[3] / 2, x + it[3] / 2]
                        ys += [h, it[6]]
            elif k == "hline" and _finite(it[1]):
                ys.append(it[1])
            elif k == "vline" and _finite(it[1]):
                xs.append(it[1])
            elif k == "arrow":
                xs += [it[1], it[1] + it[3]]
                ys += [it[2], it[2] + it[4]]
            elif k == "text":
                xs.append(it[1])
                ys.append(it[2])
            elif k == "polygon":
                xs += [p[0] for p in it[1]]
                ys += [p[1] for p in it[1]]
            elif k == "circle":
                xs += [it[1] - it[3], it[1] + it[3]]
                ys += [it[2] - it[3], it[2] + it[3]]
            elif k in ("grid", "image"):
                rows = len(it[1])
                cols = max((len(r) for r in it[1]), default=0)
                xs += [it[2], it[2] + cols * it[4]]
                ys += [it[3], it[3] + rows * it[4]]
            elif k == "robot":
                xs += [it[1] - it[4], it[1] + it[4]]
                ys += [it[2] - it[4], it[2] + it[4]]
        if not xs:
            xs = [0, 1]
        if not ys:
            ys = [0, 1]
        x0, x1 = (self.xlim if self.xlim else (min(xs), max(xs)))
        y0, y1 = (self.ylim if self.ylim else (min(ys), max(ys)))
        if x1 - x0 < 1e-12:
            x0, x1 = x0 - 1, x1 + 1
        if y1 - y0 < 1e-12:
            y0, y1 = y0 - 1, y1 + 1
        if not self.xlim:
            pad = (x1 - x0) * 0.04
            x0, x1 = x0 - pad, x1 + pad
        if not self.ylim:
            pad = (y1 - y0) * 0.06
            y0, y1 = y0 - pad, y1 + pad
        return x0, x1, y0, y1

    def svg(self):
        W, H = self.width, self.height
        ml, mr, mt, mb = 64, 20, (44 if self.title else 20), 52
        pw, ph = W - ml - mr, H - mt - mb
        x0, x1, y0, y1 = self._bounds()
        if self.equal:
            sx, sy = pw / (x1 - x0), ph / (y1 - y0)
            s = min(sx, sy)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            x0, x1 = cx - pw / s / 2, cx + pw / s / 2
            y0, y1 = cy - ph / s / 2, cy + ph / s / 2

        def X(v):
            return ml + (v - x0) / (x1 - x0) * pw

        def Y(v):
            return mt + ph - (v - y0) / (y1 - y0) * ph

        e = html.escape
        out = ['<svg viewBox="0 0 %d %d" style="max-width:%dpx;margin:0 auto" xmlns="http://www.w3.org/2000/svg" role="img" '
               'aria-label="%s">' % (W, H, W, e(self.title))]
        out.append('<defs><clipPath id="c%d"><rect x="%d" y="%d" width="%d" height="%d"/></clipPath></defs>' % (id(self) % 100000, ml, mt, pw, ph))
        if self.title:
            out.append('<text x="%d" y="26" class="t">%s</text>' % (ml, e(self.title)))
        # grid lines and ticks
        for t in _ticks(x0, x1, 8):
            out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="g"/>' % (X(t), mt, X(t), mt + ph))
            out.append('<text x="%.1f" y="%d" class="k" text-anchor="middle">%s</text>' % (X(t), mt + ph + 18, _fmt(t)))
        for t in _ticks(y0, y1, 6):
            out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="g"/>' % (ml, Y(t), ml + pw, Y(t)))
            out.append('<text x="%d" y="%.1f" class="k" text-anchor="end">%s</text>' % (ml - 8, Y(t) + 4, _fmt(t)))
        out.append('<rect x="%d" y="%d" width="%d" height="%d" class="frame"/>' % (ml, mt, pw, ph))
        if self.xlabel:
            out.append('<text x="%.1f" y="%d" class="k" text-anchor="middle">%s</text>' % (ml + pw / 2, H - 10, e(self.xlabel)))
        if self.ylabel:
            out.append('<text transform="translate(16 %.1f) rotate(-90)" class="k" text-anchor="middle">%s</text>' % (mt + ph / 2, e(self.ylabel)))
        out.append('<g clip-path="url(#c%d)">' % (id(self) % 100000))
        legend = []
        for it in self.items:
            k = it[0]
            if k == "grid":
                cells, gx, gy, cell, low, high, col = it[1:]
                rng = (high - low) or 1.0
                for r, row in enumerate(cells):
                    for c, v in enumerate(row):
                        if v is None:
                            continue
                        a = max(0.0, min(1.0, (v - low) / rng))
                        if a <= 0.01:
                            continue
                        xa, xb = X(gx + c * cell), X(gx + (c + 1) * cell)
                        ya, yb = Y(gy + (r + 1) * cell), Y(gy + r * cell)
                        out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="rgba(%d,%d,%d,%.3f)"/>'
                                   % (xa, ya, xb - xa + 0.3, yb - ya + 0.3, col[0], col[1], col[2], a))
            elif k == "image":
                pix, gx, gy, cell = it[1:]
                rows = len(pix)
                for r, row in enumerate(pix):
                    for c, v in enumerate(row):
                        if isinstance(v, (int, float)):
                            g = int(round(255 * max(0.0, min(1.0, v))))
                            rgb = (g, g, g)
                        else:
                            rgb = tuple(int(max(0, min(255, round(x)))) for x in v[:3])
                        xa, xb = X(gx + c * cell), X(gx + (c + 1) * cell)
                        ya, yb = Y(gy + (rows - r) * cell), Y(gy + (rows - r - 1) * cell)
                        out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="rgb(%d,%d,%d)"/>'
                                   % (xa, ya, xb - xa + 0.3, yb - ya + 0.3, rgb[0], rgb[1], rgb[2]))
        for it in self.items:
            k = it[0]
            if k == "line":
                _, xs, ys, label, color, width, dash = it
                segs, cur = [], []
                for x, y in zip(xs, ys):
                    if _finite(x, y):
                        cur.append("%.2f,%.2f" % (X(x), Y(y)))
                    elif cur:
                        segs.append(cur)
                        cur = []
                if cur:
                    segs.append(cur)
                for sg in segs:
                    out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round"%s/>'
                               % (" ".join(sg), color, width, (' stroke-dasharray="%s"' % dash) if dash else ""))
                if label:
                    legend.append(("line", label, color, dash))
            elif k == "bars":
                _, xs, hs, w, label, color, base = it
                for x, h in zip(xs, hs):
                    if _finite(x, h):
                        xa, xb = X(x - w / 2), X(x + w / 2)
                        ya, yb = Y(max(h, base)), Y(min(h, base))
                        out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s" fill-opacity="0.72"/>'
                                   % (xa, ya, max(0.5, xb - xa), max(0.0, yb - ya), color))
                if label:
                    legend.append(("box", label, color, None))
            elif k == "scatter":
                _, xs, ys, label, color, r = it
                for x, y in zip(xs, ys):
                    if _finite(x, y):
                        out.append('<circle cx="%.2f" cy="%.2f" r="%s" fill="%s"/>' % (X(x), Y(y), r, color))
                if label:
                    legend.append(("dot", label, color, None))
            elif k == "hline":
                _, y, label, color, dash = it
                out.append('<line x1="%d" y1="%.2f" x2="%d" y2="%.2f" stroke="%s" stroke-width="1.6" stroke-dasharray="%s"/>' % (ml, Y(y), ml + pw, Y(y), color, dash))
                if label:
                    legend.append(("line", label, color, dash))
            elif k == "vline":
                _, x, label, color, dash = it
                out.append('<line x1="%.2f" y1="%d" x2="%.2f" y2="%d" stroke="%s" stroke-width="1.6" stroke-dasharray="%s"/>' % (X(x), mt, X(x), mt + ph, color, dash))
                if label:
                    legend.append(("line", label, color, dash))
            elif k == "arrow":
                _, x, y, dx, dy, color, width = it
                ax, ay, bx, by = X(x), Y(y), X(x + dx), Y(y + dy)
                ang = math.atan2(by - ay, bx - ax)
                hl = 9
                p1 = (bx - hl * math.cos(ang - 0.45), by - hl * math.sin(ang - 0.45))
                p2 = (bx - hl * math.cos(ang + 0.45), by - hl * math.sin(ang + 0.45))
                out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="%s"/>' % (ax, ay, bx, by, color, width))
                out.append('<path d="M%.2f %.2f L%.2f %.2f L%.2f %.2f Z" fill="%s"/>' % (bx, by, p1[0], p1[1], p2[0], p2[1], color))
            elif k == "text":
                _, x, y, s, color, size = it
                out.append('<text x="%.2f" y="%.2f" font-size="%s"%s>%s</text>' % (X(x), Y(y), size, (' fill="%s"' % color) if color else ' class="k"', e(s)))
            elif k == "polygon":
                _, pts, fill, stroke, label = it
                out.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.5"/>' % (" ".join("%.2f,%.2f" % (X(a), Y(b)) for a, b in pts), fill, stroke))
                if label:
                    legend.append(("box", label, stroke, None))
            elif k == "circle":
                _, x, y, radius, fill, stroke, width = it
                rx = abs(X(x + radius) - X(x))
                ry = abs(Y(y + radius) - Y(y))
                out.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s" stroke="%s" stroke-width="%s"/>' % (X(x), Y(y), rx, ry, fill, stroke, width))
            elif k == "robot":
                _, x, y, th, size, color, label = it
                pts = [(x + size * math.cos(th), y + size * math.sin(th)),
                       (x + size * 0.6 * math.cos(th + 2.5), y + size * 0.6 * math.sin(th + 2.5)),
                       (x + size * 0.6 * math.cos(th - 2.5), y + size * 0.6 * math.sin(th - 2.5))]
                out.append('<polygon points="%s" fill="%s" stroke="#17140f" stroke-width="1.2"/>' % (" ".join("%.2f,%.2f" % (X(a), Y(b)) for a, b in pts), color))
                if label:
                    legend.append(("box", label, color, None))
        out.append("</g>")
        if legend and self.legend:
            lx, ly = ml + 12, mt + 12
            boxw = max(len(l[1]) for l in legend) * 7.2 + 40
            out.append('<rect x="%d" y="%d" width="%.0f" height="%d" rx="6" class="lg"/>' % (lx - 6, ly - 4, boxw, 22 * len(legend) + 6))
            for i, (kind, label, color, dash) in enumerate(legend):
                yy = ly + 12 + i * 22
                if kind == "line":
                    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="3"%s/>' % (lx, yy, lx + 22, yy, color, (' stroke-dasharray="%s"' % dash) if dash else ""))
                elif kind == "dot":
                    out.append('<circle cx="%d" cy="%d" r="4.5" fill="%s"/>' % (lx + 11, yy, color))
                else:
                    out.append('<rect x="%d" y="%d" width="22" height="12" fill="%s" opacity="0.7"/>' % (lx, yy - 6, color))
                out.append('<text x="%d" y="%d" class="k">%s</text>' % (lx + 30, yy + 4, e(label)))
        out.append("</svg>")
        return "".join(out)


_CSS = """
:root{color-scheme:light dark}
body{margin:0;font:16px/1.55 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;background:#fff;color:#17140f}
main{max-width:900px;margin:0 auto;padding:28px 16px 60px}
pre.log{font:13px/1.5 ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:rgba(127,127,127,.08);border-radius:8px;padding:10px 12px}
h1{font-size:34px;line-height:1.1;margin:0 0 8px}
p{max-width:70ch}
.fig{border:1px solid #e5dfd7;border-radius:12px;padding:8px;margin:18px 0;background:#fff}
svg{display:block;width:100%;height:auto}
svg text{font:13px system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif}
svg .t{font-size:17px;font-weight:700;fill:#17140f}
svg .k{fill:#5f5850}
svg .g{stroke:#ece7e0;stroke-width:1}
svg .frame{fill:none;stroke:#cfc7bc}
svg .lg{fill:#ffffff;fill-opacity:.88;stroke:#e5dfd7}
table{border-collapse:collapse;margin:14px 0;font-size:15px}
td,th{padding:6px 12px;border-bottom:1px solid #e5dfd7;text-align:left}
td.n{text-align:right;font-variant-numeric:tabular-nums}
.foot{color:#7d756c;font-size:13px;margin-top:30px}
@media (prefers-color-scheme:dark){
 body{background:#151311;color:#f3eee8}
 .fig{background:#1d1a17;border-color:#2f2a25}
 svg .t{fill:#f3eee8} svg .k{fill:#b4aba0} svg .g{stroke:#2f2a25} svg .frame{stroke:#423b34}
 svg .lg{fill:#1d1a17;stroke:#2f2a25}
 td,th{border-color:#2f2a25}
}
"""


def save_html(path, figures, title="Report", notes=None, table=None, open_browser=False):
    """Write figures (and optional notes and a table) to a standalone HTML file.

    notes: a string or a list of strings (paragraphs; a note containing newlines is shown as a log block).
    table: a list of rows; the first row is the header.
    Returns the absolute path as a string.
    """
    e = html.escape
    parts = ["<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>",
             "<meta name='viewport' content='width=device-width, initial-scale=1'>",
             "<title>%s</title><style>%s</style></head><body><main>" % (e(title), _CSS),
             "<h1>%s</h1>" % e(title)]
    if notes:
        for n in ([notes] if isinstance(notes, str) else notes):
            n = str(n)
            if "\n" in n:            # multi-line notes (logs, transcripts) keep their line breaks
                parts.append("<pre class='log'>%s</pre>" % e(n))
            else:
                parts.append("<p>%s</p>" % e(n))
    if table:
        parts.append("<table><thead><tr>%s</tr></thead><tbody>" % "".join("<th>%s</th>" % e(str(c)) for c in table[0]))
        for row in table[1:]:
            parts.append("<tr>%s</tr>" % "".join(
                "<td class='n'>%s</td>" % e(str(c)) if isinstance(c, (int, float)) else "<td>%s</td>" % e(str(c)) for c in row))
        parts.append("</tbody></table>")
    for f in figures:
        parts.append("<div class='fig'>%s</div>" % f.svg())
    parts.append("<p class='foot'>Drawn by robolib.plot, offline.</p></main></body></html>")
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(parts), encoding="utf-8")
    if open_browser:
        try:
            webbrowser.open(p.resolve().as_uri())
        except Exception:
            pass
    return str(p.resolve())
