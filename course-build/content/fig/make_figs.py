#!/usr/bin/env python3
"""Generate the course's diagrams as SVG files in this folder.

The SVGs use CSS classes (defined in shell/app.css and shell/print.html) so they follow
light and dark mode:  s/s2 ink strokes, sm muted, sl faint grid, so/sb/sg orange/blue/green
strokes, fi/fo/fb/fg/fm fills, fot/fbt tinted fills, fbg background fill, t/tm text, ti italic.
Run:  python3 make_figs.py
"""
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARK = "".join(
    f'<marker id="ah-{k}" viewBox="0 0 10 10" refX="8.5" refY="5" markerUnits="userSpaceOnUse" '
    f'markerWidth="11" markerHeight="11" orient="auto-start-reverse"><path d="M0 0.5L10 5L0 9.5z" class="{c}"/></marker>'
    for k, c in [("i", "fi"), ("o", "fo"), ("b", "fb"), ("g", "fg"), ("m", "fm")])


def svg(name, w, h, label, body):
    out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
           f'<defs>{MARK}</defs>{body}</svg>\n')
    (HERE / f"{name}.svg").write_text(out, "utf-8")


def line(x1, y1, x2, y2, cls="s", arrow=None, extra=""):
    m = f' marker-end="url(#ah-{arrow})"' if arrow else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{cls}"{m}{extra}/>'


def text(x, y, s, cls="t", anchor="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{extra}>{s}</text>'


def poly(pts, cls="s", close=False):
    tag = "polygon" if close else "polyline"
    return f'<{tag} points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" class="{cls}"/>'


def grid(x0, y0, nx, ny, step):
    out = []
    for i in range(nx + 1):
        out.append(line(x0 + i * step, y0, x0 + i * step, y0 - ny * step, "sl"))
    for j in range(ny + 1):
        out.append(line(x0, y0 - j * step, x0 + nx * step, y0 - j * step, "sl"))
    return "".join(out)


def robot_marker(x, y, th, size=16, cls="fo"):
    pts = [(x + size * math.cos(th), y - size * math.sin(th)),
           (x + size * 0.62 * math.cos(th + 2.45), y - size * 0.62 * math.sin(th + 2.45)),
           (x + size * 0.62 * math.cos(th - 2.45), y - size * 0.62 * math.sin(th - 2.45))]
    return poly(pts, cls + " s2", close=True)


def fig_vectors():
    b = []
    u = 40
    # left panel: tip to tail
    ox, oy = 40, 262
    b.append(grid(ox, oy, 5, 5, u))
    b.append(line(ox, oy, ox + 3 * u, oy, "so", "o"))
    b.append(line(ox + 3 * u, oy, ox + 3 * u, oy - 4 * u, "sb", "b"))
    b.append(line(ox, oy, ox + 3 * u, oy - 4 * u, "s", "i"))
    b.append(text(ox + 1.5 * u, oy + 20, "(3, 0)", "tm", "middle"))
    b.append(text(ox + 3 * u + 8, oy - 2 * u, "(0, 4)", "tm"))
    b.append(text(ox + 1.2 * u, oy - 2.6 * u, "(3, 4)", "t tb", "end"))
    b.append(text(ox, 22, "Adding: tip to tail", "t tb"))
    # right panel: target minus start
    ox = 360
    b.append(grid(ox, oy, 6, 5, u))
    rx, ry = ox + 1 * u, oy - 1 * u
    dx, dy = ox + 4 * u, oy - 5 * u
    b.append(line(ox, oy, rx, ry, "sm dash", "m"))
    b.append(line(ox, oy, dx, dy, "sm dash", "m"))
    b.append(line(rx, ry, dx, dy, "so", "o"))
    b.append(robot_marker(rx, ry, math.atan2(4, 3), 15))
    b.append(f'<rect x="{dx - 9}" y="{dy - 9}" width="18" height="18" rx="3" class="fi"/>')
    b.append(text(rx + 6, ry + 22, "robot (1, 1)", "tm"))
    b.append(text(dx + 14, dy + 5, "dock (4, 5)", "tm"))
    b.append(text(ox + 2.6 * u, oy - 2.4 * u, "dock − robot", "t tb", "start"))
    b.append(text(ox + 2.6 * u, oy - 2.4 * u + 18, "= (3, 4)", "t", "start"))
    b.append(text(ox, 22, "Subtracting: the arrow between points", "t tb"))
    svg("vectors", 640, 290, "Vector addition and subtraction", "".join(b))


def fig_unitcircle():
    b = []
    cx, cy, r = 190, 160, 115
    th = math.radians(35)
    b.append(line(cx - r - 30, cy, cx + r + 30, cy, "sm", "m"))
    b.append(line(cx, cy + r + 20, cx, cy - r - 30, "sm", "m"))
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" class="s2" fill="none"/>')
    px, py = cx + r * math.cos(th), cy - r * math.sin(th)
    b.append(line(cx, cy, px, py, "s"))
    b.append(line(cx, cy, px, cy, "so"))
    b.append(line(px, cy, px, py, "sb"))
    b.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" class="fo"/>')
    ar = 34
    b.append(f'<path d="M{cx + ar} {cy} A{ar} {ar} 0 0 0 {cx + ar * math.cos(th):.1f} {cy - ar * math.sin(th):.1f}" class="s2" fill="none"/>')
    b.append(text(cx + 42, cy - 9, "θ", "t ti"))
    b.append(text((cx + px) / 2, cy + 22, "cos θ", "t", "middle", ' style="fill:var(--orange-d)"'))
    b.append(text(px + 8, (cy + py) / 2 + 5, "sin θ", "t", "start", ' style="fill:var(--blue)"'))
    b.append(text(px + 10, py - 8, "(cos θ, sin θ)", "t tb"))
    b.append(text((cx + px) / 2 - 12, (cy + py) / 2 - 8, "1", "t", "middle"))
    b.append(text(cx + r + 34, cy + 5, "x", "tm"))
    b.append(text(cx + 8, cy - r - 30, "y", "tm"))
    # little table
    tx, ty = 410, 92
    b.append(text(tx, ty - 34, "Values to remember", "t tb"))
    rows = [("angle", "cos", "sin"), ("0°", "1", "0"), ("90°", "0", "1"), ("180°", "−1", "0"), ("270°", "0", "−1"), ("30°", "0.866", "0.5")]
    for i, (a, c, s) in enumerate(rows):
        y = ty + i * 26
        cls = "tm" if i == 0 else "t"
        b.append(text(tx, y, a, cls))
        b.append(text(tx + 92, y, c, cls, "end" if False else "start"))
        b.append(text(tx + 160, y, s, cls))
        if i == 0:
            b.append(line(tx, y + 8, tx + 210, y + 8, "sl"))
    svg("unitcircle", 640, 300, "The unit circle: the point at angle theta is (cos theta, sin theta)", "".join(b))


def fig_frames():
    b = []
    u = 52
    ox, oy = 56, 286
    b.append(grid(ox, oy, 10, 5, u))
    b.append(line(ox, oy, ox + 2 * u, oy, "s", "i"))
    b.append(line(ox, oy, ox, oy - 2 * u, "s", "i"))
    b.append(text(ox + 2 * u + 6, oy + 18, "x_W", "t tb"))
    b.append(text(ox - 6, oy - 2 * u - 8, "y_W", "t tb"))
    b.append(text(ox - 8, oy + 20, "world origin", "tm"))
    rx, ry, th = 4.0, 2.0, math.radians(35)
    X = lambda x: ox + x * u
    Y = lambda y: oy - y * u
    b.append(line(X(0), Y(0), X(rx), Y(ry), "sm dash", "m"))
    b.append(text(X(rx / 2) + 6, Y(ry / 2) + 22, "t = (x, y)", "tm"))
    L = 1.7
    b.append(line(X(rx), Y(ry), X(rx + L * math.cos(th)), Y(ry + L * math.sin(th)), "so", "o"))
    b.append(line(X(rx), Y(ry), X(rx - L * math.sin(th)), Y(ry + L * math.cos(th)), "sb", "b"))
    b.append(text(X(rx + L * math.cos(th)) + 6, Y(ry + L * math.sin(th)) + 4, "x_R", "t tb", "start", ' style="fill:var(--orange-d)"'))
    b.append(text(X(rx - L * math.sin(th)) - 4, Y(ry + L * math.cos(th)) - 8, "y_R", "t tb", "middle", ' style="fill:var(--blue)"'))
    b.append(line(X(rx), Y(ry), X(rx + 1.2), Y(ry), "sm dash"))
    ar = 40
    b.append(f'<path d="M{X(rx) + ar} {Y(ry)} A{ar} {ar} 0 0 0 {X(rx) + ar * math.cos(th):.1f} {Y(ry) - ar * math.sin(th):.1f}" class="s2" fill="none"/>')
    b.append(text(X(rx) + ar + 6, Y(ry) - 8, "θ", "t ti"))
    b.append(f'<circle cx="{X(rx)}" cy="{Y(ry)}" r="7" class="fbg s2"/>')
    pr = (2.6, 0.9)
    pwx = rx + pr[0] * math.cos(th) - pr[1] * math.sin(th)
    pwy = ry + pr[0] * math.sin(th) + pr[1] * math.cos(th)
    b.append(line(X(rx), Y(ry), X(pwx), Y(pwy), "so dash"))
    b.append(line(X(0), Y(0), X(pwx), Y(pwy), "s2 dash"))
    b.append(f'<circle cx="{X(pwx):.1f}" cy="{Y(pwy):.1f}" r="7" class="fo"/>')
    b.append(text(X(pwx) + 12, Y(pwy) - 4, "P", "t tb"))
    b.append(text(X(pwx) + 12, Y(pwy) + 14, "p_R in the robot frame,", "tm"))
    b.append(text(X(pwx) + 12, Y(pwy) + 30, "p_W in the world frame", "tm"))
    b.append(text(X(rx) + 18, Y(ry) + 34, "robot at (x, y), heading θ", "tm", "start"))
    svg("frames", 640, 318, "World frame and robot frame", "".join(b))


def fig_slope():
    b = []
    X = lambda x: 50 + x * 54
    Y = lambda y: 250 - y * 52
    f = lambda x: 0.12 * (x - 5) ** 2 + 0.8
    df = lambda x: 0.24 * (x - 5)
    b.append(line(X(0), Y(0), X(10.3), Y(0), "sm", "m"))
    b.append(line(X(0), Y(0), X(0), Y(4.3), "sm", "m"))
    b.append(text(X(10.3), Y(0) + 20, "x", "tm", "end"))
    b.append(text(X(0) + 8, Y(4.3) + 4, "f(x)", "tm"))
    pts = [(X(x / 10), Y(f(x / 10))) for x in range(0, 101)]
    b.append(poly(pts, "s"))
    for x0, lab, anchor in [(1.6, "slope < 0", "start"), (5.0, "slope = 0: the bottom", "middle"), (8.4, "slope > 0", "end")]:
        s = df(x0)
        d = 1.15
        b.append(line(X(x0 - d), Y(f(x0) - s * d), X(x0 + d), Y(f(x0) + s * d), "sb"))
        b.append(f'<circle cx="{X(x0):.1f}" cy="{Y(f(x0)):.1f}" r="5" class="fb"/>')
        b.append(line(X(x0), Y(f(x0)) + 8, X(x0), Y(0.45), "sl"))
        b.append(text(X(x0), Y(0.25), lab, "tm", "middle"))
    # descent steps
    x, lr = 0.6, 2.2
    prev = None
    for i in range(4):
        cur = (X(x), Y(f(x)))
        if prev:
            b.append(f'<path d="M{prev[0]:.1f} {prev[1]:.1f} Q{(prev[0] + cur[0]) / 2:.1f} {min(prev[1], cur[1]) - 18:.1f} {cur[0]:.1f} {cur[1]:.1f}" class="so" fill="none" marker-end="url(#ah-o)"/>')
        b.append(f'<circle cx="{cur[0]:.1f}" cy="{cur[1]:.1f}" r="4.5" class="fo"/>')
        prev = cur
        x = x - lr * df(x)
    b.append(text(X(0.4), Y(3.85), "gradient descent: step against the slope", "t", "start", ' style="fill:var(--orange-d)"'))
    svg("slope", 640, 280, "Slopes of a curve and gradient descent steps", "".join(b))


def fig_gaussian():
    b = []
    X = lambda z: 320 + z * 72
    Y = lambda p: 236 - p * 470
    pdf = lambda z: math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
    for lo, hi, cls in [(-2, 2, "fot2"), (-1, 1, "fot")]:
        pts = [(X(lo), Y(0))] + [(X(lo + (hi - lo) * i / 80), Y(pdf(lo + (hi - lo) * i / 80))) for i in range(81)] + [(X(hi), Y(0))]
        b.append(poly(pts, cls, close=True))
    pts = [(X(z / 20), Y(pdf(z / 20))) for z in range(-80, 81)]
    b.append(poly(pts, "s"))
    b.append(line(X(-4.1), Y(0), X(4.1), Y(0), "sm"))
    for z, lab in [(-2, "μ − 2σ"), (-1, "μ − σ"), (0, "μ"), (1, "μ + σ"), (2, "μ + 2σ")]:
        b.append(line(X(z), Y(0), X(z), Y(pdf(z)), "sm dash"))
        b.append(text(X(z), Y(0) + 20, lab, "tm", "middle"))
    b.append(text(X(0), Y(0.2), "68%", "t tb", "middle"))
    b.append(text(X(0), Y(0.2) + 18, "within μ ± σ", "tm", "middle"))
    b.append(text(X(-3.05), Y(0.2), "95% within", "t tb", "middle"))
    b.append(text(X(-3.05), Y(0.2) + 18, "μ ± 2σ", "tm", "middle"))
    b.append(line(X(-3.05), Y(0.2) + 26, X(-2.2), Y(0.03), "sm"))
    b.append(text(X(1.7), Y(0.36), "the further from μ,", "tm", "start"))
    b.append(text(X(1.7), Y(0.36) + 16, "the less likely", "tm", "start"))
    svg("gaussian", 640, 270, "A Gaussian distribution with one and two standard deviations shaded", "".join(b))


def box(x, y, w, h, title, sub, cls="fbg s2"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" class="{cls}"/>'
            + text(x + w / 2, y + h / 2 - 3, title, "t tb", "middle")
            + text(x + w / 2, y + h / 2 + 17, sub, "tm", "middle"))


def fig_loop():
    b = []
    b.append(f'<rect x="200" y="14" width="240" height="46" rx="23" class="fbg2 s2"/>')
    b.append(text(320, 43, "The world", "t tb", "middle"))
    b.append(box(40, 104, 150, 70, "Sense", "read the sensors"))
    b.append(box(245, 104, 150, 70, "Think", "decide what to do"))
    b.append(box(450, 104, 150, 70, "Act", "command the motors", "fot s2"))
    b.append(line(190, 139, 241, 139, "s", "i"))
    b.append(line(395, 139, 446, 139, "s", "i"))
    b.append(f'<path d="M210 50 C140 54 115 70 115 100" class="sm" fill="none" marker-end="url(#ah-m)"/>')
    b.append(text(118, 66, "measurements", "tm", "end"))
    b.append(f'<path d="M525 100 C525 70 500 54 430 50" class="sm" fill="none" marker-end="url(#ah-m)"/>')
    b.append(text(522, 66, "forces and motion", "tm", "start"))
    b.append(f'<path d="M525 176 C525 228 115 228 115 180" class="so" fill="none" marker-end="url(#ah-o)"/>')
    b.append(text(320, 238, "repeat every period T = 1/f, for as long as the robot is on", "t", "middle", ' style="fill:var(--orange-d)"'))
    svg("loop", 640, 250, "The sense, think, act loop", "".join(b))


def fig_diffdrive():
    b = []
    cx, cy, r = 250, 190, 62
    half_b = 52
    # path arc around the ICR above
    R = 150
    icx, icy = cx, cy - R
    b.append(f'<path d="M{cx} {cy} A{R} {R} 0 0 0 {icx + R * math.sin(math.radians(62)):.1f} {icy + R * math.cos(math.radians(62)):.1f}" class="so dash" fill="none" marker-end="url(#ah-o)"/>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" class="fbg2 s2"/>')
    for sign in (-1, 1):
        wy = cy + sign * half_b
        b.append(f'<rect x="{cx - 26}" y="{wy - 9}" width="52" height="18" rx="5" class="fi"/>')
    b.append(line(cx, cy, cx + 96, cy, "so", "o"))
    b.append(text(cx + 100, cy + 5, "x (forward)", "tm"))
    b.append(line(cx, cy, cx, icy + 6, "sm dash"))
    b.append(f'<circle cx="{icx}" cy="{icy}" r="5" class="fi"/>')
    b.append(text(icx + 10, icy + 4, "instantaneous centre of rotation", "tm"))
    b.append(text(cx - 10, (cy + icy) / 2 - 18, "R = v / ω", "t", "end"))
    # wheel speed arrows: left wheel (top, y left) slower, right wheel (bottom) faster
    b.append(line(cx + 30, cy - half_b, cx + 70, cy - half_b, "sb", "b"))
    b.append(text(cx + 76, cy - half_b + 5, "v_L", "t tb", "start", ' style="fill:var(--blue)"'))
    b.append(line(cx + 30, cy + half_b, cx + 112, cy + half_b, "sb", "b"))
    b.append(text(cx + 118, cy + half_b + 5, "v_R", "t tb", "start", ' style="fill:var(--blue)"'))
    # wheel base dimension
    dx = cx - 100
    b.append(line(dx, cy - half_b, dx, cy + half_b, "s2", "i", ' marker-start="url(#ah-i)"'))
    b.append(text(dx - 10, cy + 5, "b", "t ti", "end"))
    b.append(line(dx - 4, cy - half_b, cx - 30, cy - half_b, "sl"))
    b.append(line(dx - 4, cy + half_b, cx - 30, cy + half_b, "sl"))
    # formulas
    fx = 438
    b.append(text(fx, 120, "v = (v_R + v_L) / 2", "t"))
    b.append(text(fx, 150, "ω = (v_R − v_L) / b", "t"))
    b.append(text(fx, 184, "v_R > v_L: turns left", "tm"))
    b.append(text(fx, 206, "v_R = v_L: straight", "tm"))
    b.append(text(fx, 228, "v_R = −v_L: spins in place", "tm"))
    svg("diffdrive", 640, 300, "Differential drive geometry", "".join(b))


if __name__ == "__main__":
    fig_vectors()
    fig_unitcircle()
    fig_frames()
    fig_slope()
    fig_gaussian()
    fig_loop()
    fig_diffdrive()
    print("figures written:", sorted(p.name for p in HERE.glob("*.svg")))
