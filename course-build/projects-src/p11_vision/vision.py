"""Project 11: robot vision from pixels to a tiny CNN (Tasks 1 to 10).

Fill in each function or method. Delete the `raise NotImplementedError(...)` line and write
your code in its place. Check your work from the projects folder with:

    python3 check.py p11

Conventions used everywhere in this file:
  colour image  a list of rows, row 0 at the TOP; each pixel is an (r, g, b) tuple of ints 0-255
  grey image    a list of rows of floats (usually 0..1)
  coordinates   x (or u) is the column, counted from the left; y (or v) is the row, from the top
  boxes         (x0, y0, x1, y1), inclusive pixel corners
Only the standard library is used. Each docstring says exactly what to return, with an example.
"""
import math
import random
from collections import deque


# ---------------------------------------------------------------- lesson 1: images as data

def to_gray(img):
    """Task 1 (lesson 1). Convert a colour image to grey levels in 0..1.

    Use the standard luma weights: grey = (0.299 r + 0.587 g + 0.114 b) / 255.
    Return a new list of rows of floats with the same width and height.
    Example: to_gray([[(255, 255, 255), (255, 0, 0)]]) == [[1.0, 0.299]] (to rounding)
    """
    return [[(0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]) / 255.0 for p in row] for row in img]


def rgb_to_hsv(r, g, b):
    """Task 2 (lesson 1), part 1. Convert one pixel (ints 0-255) to (hue, saturation, value).

    hue in degrees 0 <= h < 360, saturation and value in 0..1:
      v = max(r, g, b) / 255;  mx, mn = max and min of r, g, b;  s = 0 if mx == 0 else (mx - mn) / mx
      if mx == mn: h = 0.0
      elif mx == r: h = 60 * ((g - b) / (mx - mn)) mod 360
      elif mx == g: h = 60 * ((b - r) / (mx - mn)) + 120
      else:         h = 60 * ((r - g) / (mx - mn)) + 240
    Examples: (255, 0, 0) -> (0.0, 1.0, 1.0); (0, 255, 0) -> (120.0, 1.0, 1.0); (0, 0, 0) -> (0.0, 0.0, 0.0)
    """
    mx, mn = max(r, g, b), min(r, g, b)
    v = mx / 255.0
    s = 0.0 if mx == 0 else (mx - mn) / mx
    if mx == mn:
        h = 0.0
    elif mx == r:
        h = (60.0 * (g - b) / (mx - mn)) % 360.0
    elif mx == g:
        h = 60.0 * (b - r) / (mx - mn) + 120.0
    else:
        h = 60.0 * (r - g) / (mx - mn) + 240.0
    return h, s, v


def color_mask(img, hue_lo, hue_hi, s_min=0.4, v_min=0.2):
    """Task 2 (lesson 1), part 2. Return a mask (rows of 0/1 ints): 1 where the pixel's colour is
    in the hue range and saturated and bright enough (s >= s_min and v >= v_min).

    The hue range runs from hue_lo up to hue_hi, inclusive. If hue_lo > hue_hi, the range WRAPS
    around 360: color_mask(img, 345, 15) keeps hues 345..360 and 0..15, which is how you find red.
    """
    out = []
    for row in img:
        r_out = []
        for p in row:
            h, s, v = rgb_to_hsv(p[0], p[1], p[2])
            inside = hue_lo <= h <= hue_hi if hue_lo <= hue_hi else (h >= hue_lo or h <= hue_hi)
            r_out.append(1 if inside and s >= s_min and v >= v_min else 0)
        out.append(r_out)
    return out


def connected_components(mask, min_area=1):
    """Task 3 (lesson 1). Find the blobs of 1s in a mask, using 4-connectivity (up, down, left, right).

    Return a list of dicts, one per blob with at least min_area pixels, sorted by area,
    biggest first (ties: keep the order in which blobs were found, scanning rows top to bottom):
        {"area": number of pixels,
         "bbox": (x0, y0, x1, y1)   the smallest box holding every pixel, inclusive,
         "centroid": (cx, cy)}      the mean x and mean y of the blob's pixels (floats)
    Hint: scan every pixel; when you meet an unvisited 1, flood-fill from it with a queue (BFS).
    """
    H, W = len(mask), len(mask[0]) if mask else 0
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


def pixel_to_bearing(u, width, fov_deg=60.0):
    """Task 4 (lesson 1). The bearing (radians) of image column u for a pinhole camera.

    The focal length in pixels is f = (width / 2) / tan(fov / 2), and the image centre is at
    cx = (width - 1) / 2. Return atan((cx - u) / f): POSITIVE means the object is to the LEFT
    (counterclockwise, as everywhere in robotics), negative to the right, 0 straight ahead.
    Example: pixel_to_bearing(0, 81) is about +0.524 rad (30 degrees, half of a 60-degree view).
    """
    f = (width / 2.0) / math.tan(math.radians(fov_deg) / 2.0)
    return math.atan(((width - 1) / 2.0 - u) / f)


# ---------------------------------------------------------------- lesson 2: convolutions and CNNs

def convolve2d(img, kernel, padding=0, stride=1):
    """Task 5 (lesson 2). Slide `kernel` (a k x k list of rows) over the grey image `img`.

    As in deep learning libraries, this is cross-correlation: the kernel is NOT flipped.
      1. Pad the image with `padding` rows and columns of zeros on every side.
      2. For each top-left position (i, j) = (0, 0), (0, stride), ... where the kernel fits,
         out[i // stride][j // stride] = sum over a, b of padded[i + a][j + b] * kernel[a][b]
    The output has (H + 2*padding - k) // stride + 1 rows, and the same formula for columns.
    Example: a 5x5 image with a 3x3 kernel gives 3x3; with padding=1 it stays 5x5.
    """
    k = len(kernel)
    H, W = len(img), len(img[0])
    P = padding
    padded = [[0.0] * (W + 2 * P) for _ in range(P)] + \
             [[0.0] * P + list(row) + [0.0] * P for row in img] + \
             [[0.0] * (W + 2 * P) for _ in range(P)]
    Hp, Wp = H + 2 * P, W + 2 * P
    out = []
    for i in range(0, Hp - k + 1, stride):
        row = []
        for j in range(0, Wp - k + 1, stride):
            s = 0.0
            for a in range(k):
                pa, ka = padded[i + a], kernel[a]
                for b in range(k):
                    s += pa[j + b] * ka[b]
            row.append(s)
        out.append(row)
    return out


SOBEL_X = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]
SOBEL_Y = [[-1, -2, -1], [0, 0, 0], [1, 2, 1]]


def sobel(img):
    """Task 6 (lesson 2). Edge strength with the Sobel filters SOBEL_X and SOBEL_Y (defined above).

    Convolve with each filter using padding=1 (so the size is unchanged) and return a tuple
    (gx, gy, magnitude), where magnitude[i][j] = sqrt(gx[i][j]**2 + gy[i][j]**2).
    gx is large at vertical edges (brightness changing from left to right).
    """
    gx = convolve2d(img, SOBEL_X, padding=1)
    gy = convolve2d(img, SOBEL_Y, padding=1)
    mag = [[math.hypot(a, b) for a, b in zip(ra, rb)] for ra, rb in zip(gx, gy)]
    return gx, gy, mag


def max_pool(fmap, size=2):
    """Task 7 (lesson 2). Max pooling with a size x size window and stride = size.

    out[i][j] = the largest value in fmap rows i*size .. i*size+size-1 and the same columns.
    Rows or columns left over at the edge (when the size does not divide evenly) are dropped.
    Example: max_pool([[1, 2, 0], [3, 4, 9], [5, 6, 7]]) == [[4]]
    """
    H, W = len(fmap) // size, len(fmap[0]) // size
    return [[max(fmap[i * size + a][j * size + b] for a in range(size) for b in range(size))
             for j in range(W)] for i in range(H)]


def softmax(z):
    """Provided. Numerically stable softmax of a list of numbers."""
    m = max(z)
    e = [math.exp(v - m) for v in z]
    s = sum(e)
    return [v / s for v in e]


class TinyCNN:
    """A tiny convolutional network for small grey images (Tasks 8 and 9).

        image (S x S) -> n_filters 3x3 convolutions (no padding) + bias -> ReLU
                      -> 2x2 max pooling -> flatten -> dense layer -> softmax over n_classes

    Parameters (provided by __init__):
      K[f][a][b]  the 3x3 kernel of filter f      kb[f]  its bias
      W[c][i]     dense weight from feature i to class c      b[c]  class bias
    The flattened feature order is: for f in filters, for each pooled row, for each pooled column.
    """

    def __init__(self, n_filters=4, size=8, n_classes=3, rng=None):
        rng = rng or random.Random(0)
        self.n_filters, self.size, self.n_classes = n_filters, size, n_classes
        self.conv_size = size - 2
        self.pool_size = self.conv_size // 2
        self.n_features = n_filters * self.pool_size * self.pool_size
        self.K = [[[rng.gauss(0, 1 / 3) for _ in range(3)] for _ in range(3)] for _ in range(n_filters)]
        self.kb = [0.0] * n_filters
        sc = 1 / math.sqrt(self.n_features)
        self.W = [[rng.gauss(0, sc) for _ in range(self.n_features)] for _ in range(n_classes)]
        self.b = [0.0] * n_classes
        self.cache = None

    def forward(self, x):
        """Task 8 (lesson 2). Run the network on one image x (S x S grey) and return the list of
        class probabilities.

          1. For each filter f: conv[f] = convolve2d(x, K[f]) with kb[f] added to every value,
             then ReLU (max(0, v)).
          2. Pool each map with 2x2 max pooling. Remember WHERE each maximum came from: you need
             it in backward. Flatten the pooled maps into one feature list (order above).
          3. logits[c] = b[c] + sum_i W[c][i] * features[i]; return softmax(logits).
        Store whatever backward needs in self.cache, for example (x, conv, argmax positions,
        features, probs).
        """
        conv = []
        for f in range(self.n_filters):
            m = convolve2d(x, self.K[f])
            conv.append([[max(0.0, v + self.kb[f]) for v in row] for row in m])
        feats, where = [], []
        P = self.pool_size
        for f in range(self.n_filters):
            cf = conv[f]
            for i in range(P):
                for j in range(P):
                    best, pos = -1.0, None
                    for a in range(2):
                        for b in range(2):
                            v = cf[2 * i + a][2 * j + b]
                            if v > best:
                                best, pos = v, (2 * i + a, 2 * j + b)
                    feats.append(best)
                    where.append((f, pos[0], pos[1]))
        logits = [self.b[c] + sum(w * v for w, v in zip(self.W[c], feats)) for c in range(self.n_classes)]
        probs = softmax(logits)
        self.cache = (x, conv, where, feats, probs)
        return probs

    def predict(self, x):
        """Provided. The most likely class for image x."""
        p = self.forward(x)
        return max(range(len(p)), key=lambda c: p[c])

    def backward(self, label):
        """Task 9 (lesson 2), part 1. Gradients of the cross-entropy loss -log(probs[label]) for the
        image of the LAST forward call. Return a dict {"K": dK, "kb": dkb, "W": dW, "b": db} with
        the same shapes as the parameters.

          dlogits[c] = probs[c] - (1 if c == label else 0)          (softmax + cross-entropy)
          db[c] = dlogits[c];  dW[c][i] = dlogits[c] * features[i]
          dfeatures[i] = sum_c dlogits[c] * W[c][i]
          Max pooling sends dfeatures[i] only to the position its maximum came from.
          ReLU passes a gradient only where its output was > 0.
          For a conv output position (i, j) of filter f with gradient g:
            dkb[f] += g;  dK[f][a][b] += g * x[i + a][j + b]
        """
        x, conv, where, feats, probs = self.cache
        dlog = [p - (1.0 if c == label else 0.0) for c, p in enumerate(probs)]
        dW = [[d * v for v in feats] for d in dlog]
        db = list(dlog)
        dK = [[[0.0] * 3 for _ in range(3)] for _ in range(self.n_filters)]
        dkb = [0.0] * self.n_filters
        for i, (f, r, c) in enumerate(where):
            g = sum(dlog[k] * self.W[k][i] for k in range(self.n_classes))
            if g == 0.0 or conv[f][r][c] <= 0.0:
                continue
            dkb[f] += g
            for a in range(3):
                for b2 in range(3):
                    dK[f][a][b2] += g * x[r + a][c + b2]
        return {"K": dK, "kb": dkb, "W": dW, "b": db}

    def train_step(self, x, label, lr=0.05):
        """Task 9 (lesson 2), part 2. One step of stochastic gradient descent on one image:
        forward, backward, then move every parameter by -lr * its gradient.
        Return the loss before the update, -log(probs[label]) (use max(probs[label], 1e-12)).
        """
        probs = self.forward(x)
        loss = -math.log(max(probs[label], 1e-12))
        g = self.backward(label)
        for f in range(self.n_filters):
            for a in range(3):
                for b2 in range(3):
                    self.K[f][a][b2] -= lr * g["K"][f][a][b2]
            self.kb[f] -= lr * g["kb"][f]
        for c in range(self.n_classes):
            row, grow = self.W[c], g["W"][c]
            for i in range(self.n_features):
                row[i] -= lr * grow[i]
            self.b[c] -= lr * g["b"][c]
        return loss


def train_cnn(model, X, y, epochs=10, lr=0.05, rng=None):
    """Provided. Shuffle every epoch and call train_step on each image. Returns the mean loss per epoch."""
    rng = rng or random.Random(0)
    order = list(range(len(X)))
    history = []
    for _ in range(epochs):
        rng.shuffle(order)
        history.append(sum(model.train_step(X[i], y[i], lr) for i in order) / len(order))
    return history


# ---------------------------------------------------------------- lesson 3: modern perception

def iou(a, b):
    """Task 10 (lesson 3), part 1. Intersection over union of two boxes (x0, y0, x1, y1).

    Treat the boxes as continuous rectangles (area = (x1 - x0) * (y1 - y0)), not pixel counts.
    Return intersection area / union area, or 0.0 when they do not overlap.
    Example: iou((0, 0, 2, 2), (1, 1, 3, 3)) == 1 / 7
    """
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    if inter <= 0:
        return 0.0
    area = lambda r: (r[2] - r[0]) * (r[3] - r[1])
    return inter / (area(a) + area(b) - inter)


def nms(boxes, scores, iou_threshold=0.5):
    """Task 10 (lesson 3), part 2. Non-maximum suppression: remove duplicate detections.

    Go through the boxes from the highest score to the lowest (ties: lower index first). Keep a
    box unless its IoU with a box you have ALREADY kept is greater than iou_threshold.
    Return the indices of the kept boxes, in the order they were kept.
    """
    order = sorted(range(len(boxes)), key=lambda i: (-scores[i], i))
    keep = []
    for i in order:
        if all(iou(boxes[i], boxes[k]) <= iou_threshold for k in keep):
            keep.append(i)
    return keep
