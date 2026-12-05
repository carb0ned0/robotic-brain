"""Simulated camera images for Module 11 and later projects.

Images are lists of rows (row 0 at the top); each pixel is an (r, g, b) tuple of 0-255 ints.
Grey images are lists of rows of floats in 0..1.

    render_scene(...)    a warehouse camera view with a red box to find, plus distractors
    shapes_dataset(...)  small grey images of squares, plus signs and crosses, for a tiny CNN
    find_red_box(img)    the reference red-box finder (Project 11, Tasks 1-4), for later projects
"""
import colorsys
import math
import random
from collections import deque

FOV_DEG = 60.0


def _clamp(v):
    return max(0, min(255, int(round(v))))


def render_scene(width=80, height=60, box_u=None, box_dist=None, light=1.0, seed=0, distractors=True, noise=6.0):
    """A camera view of a warehouse aisle with one red box on the floor.

    box_u     the column of the box centre (default: random)
    box_dist  distance to the box in metres, 1-4 (default: random); closer boxes look bigger
    light     overall brightness (0.5 = dim evening light, 1.3 = bright)
    Returns (pixels, info) where info = {"box": (x0, y0, x1, y1), "centre": (u, v), "dist": d}.
    """
    rng = random.Random(seed)
    if box_dist is None:
        box_dist = rng.uniform(1.2, 3.5)
    size = int(round(26 / box_dist))
    if box_u is None:
        box_u = rng.uniform(size, width - size)
    horizon = int(height * 0.45)
    img = []
    for y in range(height):
        row = []
        for x in range(width):
            if y < horizon:
                g = 205 - 25 * y / horizon
                px = (g, g, g - 6)
            else:
                t = (y - horizon) / (height - horizon)
                px = (150 - 30 * t, 140 - 30 * t, 128 - 28 * t)
            row.append(list(px))
        img.append(row)

    def rect(x0, y0, x1, y1, color):
        for yy in range(max(0, y0), min(height, y1 + 1)):
            for xx in range(max(0, x0), min(width, x1 + 1)):
                img[yy][xx] = list(color)

    # shelves on both sides, with boxes of other colours on them
    rect(0, 4, 13, horizon + 12, (45, 62, 110))
    rect(width - 14, 4, width - 1, horizon + 12, (45, 62, 110))
    for k in range(3):
        rect(1, 6 + 10 * k, 12, 7 + 10 * k, (200, 200, 205))
        rect(width - 13, 6 + 10 * k, width - 2, 7 + 10 * k, (200, 200, 205))
    if distractors:
        rect(2, 9, 7, 15, (165, 112, 62))            # a cardboard box (brown, hue about 30 degrees)
        rect(width - 11, 19, width - 5, 25, (240, 140, 35))   # an orange crate
        rect(4, 20, 10, 25, (90, 140, 70))           # a green bin
    # the red box sits on the floor; its bottom edge moves down as it comes closer
    bottom = min(height - 2, horizon + int(round(30 / box_dist)))
    x0, x1 = int(round(box_u - size / 2)), int(round(box_u + size / 2))
    y0, y1 = bottom - size, bottom
    top = max(2, size // 4)
    rect(x0, y0 - top, x1, y0 - 1, (225, 75, 62))      # lit top face
    rect(x0, y0, x1, y1, (190, 32, 28))                # front face
    rect(x0 + 1, y1 + 1, x1 + 2, min(height - 1, y1 + 2), (95, 88, 80))   # shadow
    out = []
    for row in img:
        out.append([tuple(_clamp(c * light + rng.gauss(0, noise)) for c in px) for px in row])
    box = (max(0, x0), max(0, y0 - top), min(width - 1, x1), min(height - 1, y1))
    return out, {"box": box, "centre": ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), "dist": box_dist}


_SHAPES = ("square", "plus", "cross")


def _shape_pixels(kind):
    if kind == "square":
        return [(r, c) for r in range(5) for c in range(5) if r in (0, 4) or c in (0, 4)]
    if kind == "plus":
        return [(r, 2) for r in range(5)] + [(2, c) for c in range(5) if c != 2]
    return [(i, i) for i in range(5)] + [(i, 4 - i) for i in range(5) if i != 2]


def shapes_dataset(n=300, size=8, seed=0, noise=0.12):
    """n grey images (size x size, values 0..1) of a square outline, a plus or a diagonal cross,
    drawn 5 pixels wide at a random position and brightness, with noise.
    Returns (X, y, names): X[i][row][col], y[i] in 0..2, names = ("square", "plus", "cross")."""
    rng = random.Random(seed)
    X, y = [], []
    for i in range(n):
        label = i % 3
        img = [[0.0] * size for _ in range(size)]
        dr, dc = rng.randint(0, size - 5), rng.randint(0, size - 5)
        ink = rng.uniform(0.6, 1.0)
        for r, c in _shape_pixels(_SHAPES[label]):
            img[r + dr][c + dc] = ink
        img = [[min(1.0, max(0.0, v + rng.gauss(0, noise))) for v in row] for row in img]
        X.append(img)
        y.append(label)
    order = list(range(n))
    rng.shuffle(order)
    return [X[i] for i in order], [y[i] for i in order], _SHAPES


# ---------------------------------------------------------------- reference vision helpers

def to_gray(img):
    return [[(0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]) / 255.0 for p in row] for row in img]


def red_mask(img, s_min=0.45, v_min=0.25, hue_band=15.0):
    out = []
    for row in img:
        r_out = []
        for p in row:
            h, s, v = colorsys.rgb_to_hsv(p[0] / 255.0, p[1] / 255.0, p[2] / 255.0)
            h *= 360.0
            r_out.append(1 if (h <= hue_band or h >= 360 - hue_band) and s >= s_min and v >= v_min else 0)
        out.append(r_out)
    return out


def blobs(mask, min_area=1):
    H, W = len(mask), len(mask[0])
    seen = [[False] * W for _ in range(H)]
    found = []
    for y in range(H):
        for x in range(W):
            if mask[y][x] and not seen[y][x]:
                q = deque([(x, y)])
                seen[y][x] = True
                pts = []
                while q:
                    cx, cy = q.popleft()
                    pts.append((cx, cy))
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < W and 0 <= ny < H and mask[ny][nx] and not seen[ny][nx]:
                            seen[ny][nx] = True
                            q.append((nx, ny))
                if len(pts) >= min_area:
                    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                    found.append({"area": len(pts), "bbox": (min(xs), min(ys), max(xs), max(ys)),
                                  "centroid": (sum(xs) / len(pts), sum(ys) / len(pts))})
    found.sort(key=lambda b: -b["area"])
    return found


def bearing(u, width, fov_deg=FOV_DEG):
    f = (width / 2) / math.tan(math.radians(fov_deg) / 2)
    return math.atan(((width - 1) / 2 - u) / f)


def find_red_box(img, min_area=12):
    """Returns (bearing_rad, blob) for the biggest red blob, or None if there is none."""
    found = blobs(red_mask(img), min_area)
    if not found:
        return None
    return bearing(found[0]["centroid"][0], len(img[0])), found[0]
