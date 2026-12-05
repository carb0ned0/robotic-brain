"""Tests for Project 11. Run them with:  python3 check.py p11"""
import math
import random
import unittest

import vision as V


def img_of(rows):
    return [list(r) for r in rows]


class Task01_ToGray(unittest.TestCase):
    """Task 1 - to_gray (lesson 1)"""

    def test_white_black_and_red(self):
        g = V.to_gray([[(255, 255, 255), (0, 0, 0), (255, 0, 0)]])
        self.assertEqual(len(g), 1)
        self.assertAlmostEqual(g[0][0], 1.0, places=6)
        self.assertAlmostEqual(g[0][1], 0.0, places=6)
        self.assertAlmostEqual(g[0][2], 0.299, places=6)

    def test_green_is_brightest_primary(self):
        g = V.to_gray([[(0, 255, 0), (0, 0, 255)]])
        self.assertAlmostEqual(g[0][0], 0.587, places=6)
        self.assertAlmostEqual(g[0][1], 0.114, places=6)

    def test_shape_kept_and_input_untouched(self):
        img = [[(10, 20, 30)] * 4 for _ in range(3)]
        g = V.to_gray(img)
        self.assertEqual((len(g), len(g[0])), (3, 4))
        self.assertEqual(img[0][0], (10, 20, 30))


class Task02_Colour(unittest.TestCase):
    """Task 2 - rgb_to_hsv and color_mask (lesson 1)"""

    def test_primaries(self):
        for rgb, h in [((255, 0, 0), 0.0), ((0, 255, 0), 120.0), ((0, 0, 255), 240.0), ((255, 255, 0), 60.0)]:
            hh, s, v = V.rgb_to_hsv(*rgb)
            self.assertAlmostEqual(hh, h, places=6, msg=str(rgb))
            self.assertAlmostEqual(s, 1.0, places=6)
            self.assertAlmostEqual(v, 1.0, places=6)

    def test_grey_and_black(self):
        self.assertEqual(V.rgb_to_hsv(0, 0, 0), (0.0, 0.0, 0.0))
        h, s, v = V.rgb_to_hsv(128, 128, 128)
        self.assertEqual((h, s), (0.0, 0.0))
        self.assertAlmostEqual(v, 128 / 255, places=6)

    def test_magenta_ish_red_wraps_below_360(self):
        h, s, v = V.rgb_to_hsv(255, 0, 40)
        self.assertTrue(350 < h < 360, h)

    def test_mask_plain_range(self):
        img = [[(0, 200, 0), (200, 0, 0), (0, 0, 200)]]
        self.assertEqual(V.color_mask(img, 100, 140), [[1, 0, 0]])

    def test_mask_wraps_for_red(self):
        img = [[(200, 0, 0), (255, 0, 40), (255, 60, 0), (0, 200, 0)]]   # hues 0, ~351, ~14, 120
        self.assertEqual(V.color_mask(img, 345, 15), [[1, 1, 1, 0]])

    def test_mask_needs_saturation_and_brightness(self):
        img = [[(200, 180, 180), (40, 0, 0), (220, 20, 20)]]   # pale pink, very dark red, red
        self.assertEqual(V.color_mask(img, 345, 15, s_min=0.4, v_min=0.2), [[0, 0, 1]])


class Task03_Components(unittest.TestCase):
    """Task 3 - connected_components (lesson 1)"""

    def test_two_blobs_sorted_by_area(self):
        mask = [[1, 1, 0, 0, 0],
                [1, 1, 0, 0, 1],
                [0, 0, 0, 0, 1],
                [0, 0, 0, 0, 1]]
        b = V.connected_components(mask)
        self.assertEqual([x["area"] for x in b], [4, 3])
        self.assertEqual(b[0]["bbox"], (0, 0, 1, 1))
        self.assertEqual(b[1]["bbox"], (4, 1, 4, 3))
        self.assertAlmostEqual(b[0]["centroid"][0], 0.5)
        self.assertAlmostEqual(b[1]["centroid"][1], 2.0)

    def test_diagonal_pixels_are_separate(self):
        mask = [[1, 0], [0, 1]]
        self.assertEqual(len(V.connected_components(mask)), 2)

    def test_min_area_filters_noise(self):
        mask = [[1, 0, 0, 0], [0, 0, 1, 1], [0, 0, 1, 1]]
        b = V.connected_components(mask, min_area=2)
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0]["area"], 4)

    def test_u_shape_is_one_blob(self):
        mask = [[1, 0, 1], [1, 0, 1], [1, 1, 1]]
        b = V.connected_components(mask)
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0]["area"], 7)

    def test_empty_mask(self):
        self.assertEqual(V.connected_components([[0, 0], [0, 0]]), [])


class Task04_Bearing(unittest.TestCase):
    """Task 4 - pixel_to_bearing (lesson 1)"""

    def test_centre_is_straight_ahead(self):
        self.assertAlmostEqual(V.pixel_to_bearing(40, 81), 0.0, places=9)
        self.assertAlmostEqual(V.pixel_to_bearing(39.5, 80), 0.0, places=9)

    def test_left_edge_is_positive_half_fov(self):
        self.assertAlmostEqual(V.pixel_to_bearing(0, 81), math.atan(40 / (40.5 / math.tan(math.radians(30)))), places=9)
        self.assertGreater(V.pixel_to_bearing(0, 81), 0.5)
        self.assertLess(V.pixel_to_bearing(80, 81), -0.5)

    def test_field_of_view_changes_angle(self):
        self.assertGreater(abs(V.pixel_to_bearing(0, 81, fov_deg=90)), abs(V.pixel_to_bearing(0, 81, fov_deg=60)))


class Task05_Convolve(unittest.TestCase):
    """Task 5 - convolve2d (lesson 2)"""

    def test_identity_kernel(self):
        img = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        self.assertEqual(V.convolve2d(img, [[0, 0, 0], [0, 1, 0], [0, 0, 0]]), [[5]])

    def test_not_flipped(self):
        img = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        k = [[1, 0, 0], [0, 0, 0], [0, 0, 0]]   # picks the top-left pixel under the window
        self.assertEqual(V.convolve2d(img, k), [[1]])

    def test_sizes_with_padding_and_stride(self):
        img = [[float(i + j) for j in range(5)] for i in range(5)]
        k = [[1] * 3 for _ in range(3)]
        self.assertEqual((len(V.convolve2d(img, k)), len(V.convolve2d(img, k)[0])), (3, 3))
        out = V.convolve2d(img, k, padding=1)
        self.assertEqual((len(out), len(out[0])), (5, 5))
        self.assertEqual(out[0][0], 0 + 1 + 1 + 2)            # zeros outside the image
        s = V.convolve2d(img, k, padding=1, stride=2)
        self.assertEqual((len(s), len(s[0])), (3, 3))
        self.assertEqual(s[1][1], out[2][2])

    def test_box_blur_sum(self):
        img = [[1.0] * 4 for _ in range(4)]
        self.assertEqual(V.convolve2d(img, [[1, 1], [1, 1]]), [[4.0] * 3] * 3)


class Task06_Sobel(unittest.TestCase):
    """Task 6 - sobel (lesson 2)"""

    def test_vertical_edge_lights_up_gx(self):
        img = [[0, 0, 0, 1, 1, 1] for _ in range(6)]
        gx, gy, mag = V.sobel(img)
        self.assertEqual((len(mag), len(mag[0])), (6, 6))
        self.assertEqual(gx[2][2], 4)
        self.assertEqual(gx[2][3], 4)
        self.assertEqual(gx[2][0], 0)
        self.assertEqual(gy[2][2], 0)
        self.assertAlmostEqual(mag[2][2], 4.0)

    def test_horizontal_edge_lights_up_gy(self):
        img = [[0] * 5, [0] * 5, [1] * 5, [1] * 5, [1] * 5]
        gx, gy, mag = V.sobel(img)
        self.assertEqual(gy[1][2], 4)
        self.assertEqual(gx[1][2], 0)

    def test_flat_image_has_no_inner_edges(self):
        gx, gy, mag = V.sobel([[0.5] * 5 for _ in range(5)])
        self.assertAlmostEqual(mag[2][2], 0.0)


class Task07_MaxPool(unittest.TestCase):
    """Task 7 - max_pool (lesson 2)"""

    def test_example(self):
        self.assertEqual(V.max_pool([[1, 2, 0], [3, 4, 9], [5, 6, 7]]), [[4]])

    def test_four_by_four(self):
        f = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 1, 2, 3], [4, 5, 6, 0]]
        self.assertEqual(V.max_pool(f), [[6, 8], [9, 6]])

    def test_size_three(self):
        f = [[float(i * 6 + j) for j in range(6)] for i in range(6)]
        self.assertEqual(V.max_pool(f, 3), [[14.0, 17.0], [32.0, 35.0]])


def tiny_image(seed):
    rng = random.Random(seed)
    return [[rng.random() for _ in range(6)] for _ in range(6)]


class Task08_Forward(unittest.TestCase):
    """Task 8 - TinyCNN.forward (lesson 2)"""

    def test_probabilities(self):
        m = V.TinyCNN(n_filters=3, size=6, n_classes=4, rng=random.Random(1))
        p = m.forward(tiny_image(2))
        self.assertEqual(len(p), 4)
        self.assertAlmostEqual(sum(p), 1.0, places=9)
        self.assertTrue(all(v > 0 for v in p))

    def test_matches_hand_computation(self):
        m = V.TinyCNN(n_filters=2, size=6, n_classes=3, rng=random.Random(4))
        m.kb = [0.1, -0.2]
        m.b = [0.05, 0.0, -0.1]
        x = tiny_image(5)
        feats = []
        for f in range(2):
            conv = [[max(0.0, v + m.kb[f]) for v in row] for row in V.convolve2d(x, m.K[f])]
            feats += [v for row in V.max_pool(conv) for v in row]
        logits = [m.b[c] + sum(w * v for w, v in zip(m.W[c], feats)) for c in range(3)]
        want = V.softmax(logits)
        got = m.forward(x)
        for a, b in zip(got, want):
            self.assertAlmostEqual(a, b, places=9)

    def test_predict_uses_forward(self):
        m = V.TinyCNN(n_filters=2, size=6, n_classes=3, rng=random.Random(4))
        x = tiny_image(7)
        p = m.forward(x)
        self.assertEqual(m.predict(x), p.index(max(p)))


class Task09_Backward(unittest.TestCase):
    """Task 9 - TinyCNN.backward and train_step (lesson 2)"""

    def numeric(self, m, x, label, get, set_, h=1e-5):
        old = get()
        set_(old + h)
        lp = -math.log(m.forward(x)[label])
        set_(old - h)
        lm = -math.log(m.forward(x)[label])
        set_(old)
        return (lp - lm) / (2 * h)

    def test_gradients_match_numerical(self):
        m = V.TinyCNN(n_filters=2, size=6, n_classes=3, rng=random.Random(3))
        m.kb = [0.3, 0.3]                       # keep most ReLUs active
        x, label = tiny_image(9), 2
        m.forward(x)
        g = m.backward(label)
        self.assertEqual(len(g["K"]), 2)
        self.assertEqual(len(g["W"]), 3)
        self.assertEqual(len(g["W"][0]), m.n_features)
        checks = [
            (g["b"][1], lambda: m.b[1], lambda v: m.b.__setitem__(1, v)),
            (g["W"][2][3], lambda: m.W[2][3], lambda v: m.W[2].__setitem__(3, v)),
            (g["kb"][0], lambda: m.kb[0], lambda v: m.kb.__setitem__(0, v)),
            (g["K"][1][2][0], lambda: m.K[1][2][0], lambda v: m.K[1][2].__setitem__(0, v)),
            (g["K"][0][1][1], lambda: m.K[0][1][1], lambda v: m.K[0][1].__setitem__(1, v)),
        ]
        for analytic, get, set_ in checks:
            m.forward(x)
            num = self.numeric(m, x, label, get, set_)
            self.assertAlmostEqual(analytic, num, delta=1e-5 + 1e-3 * abs(num))

    def test_train_step_lowers_loss_and_returns_it(self):
        m = V.TinyCNN(n_filters=2, size=6, n_classes=3, rng=random.Random(3))
        x = tiny_image(11)
        before = -math.log(m.forward(x)[0])
        loss = m.train_step(x, 0, lr=0.1)
        self.assertAlmostEqual(loss, before, places=9)
        after = -math.log(m.forward(x)[0])
        self.assertLess(after, before)

    def test_learns_vertical_vs_horizontal_bars(self):
        rng = random.Random(0)
        X, y = [], []
        for i in range(60):
            img = [[rng.random() * 0.1 for _ in range(6)] for _ in range(6)]
            k = rng.randint(0, 5)
            for t in range(6):
                if i % 2:
                    img[t][k] = 1.0
                else:
                    img[k][t] = 1.0
            X.append(img)
            y.append(i % 2)
        m = V.TinyCNN(n_filters=2, size=6, n_classes=2, rng=random.Random(1))
        hist = V.train_cnn(m, X, y, epochs=8, lr=0.1, rng=random.Random(2))
        self.assertLess(hist[-1], hist[0])
        acc = sum(m.predict(a) == b for a, b in zip(X, y)) / len(X)
        self.assertGreaterEqual(acc, 0.95)


class Task10_Detection(unittest.TestCase):
    """Task 10 - iou and nms (lesson 3)"""

    def test_iou_examples(self):
        self.assertAlmostEqual(V.iou((0, 0, 2, 2), (1, 1, 3, 3)), 1 / 7)
        self.assertAlmostEqual(V.iou((0, 0, 2, 2), (0, 0, 2, 2)), 1.0)
        self.assertEqual(V.iou((0, 0, 1, 1), (2, 2, 3, 3)), 0.0)
        self.assertEqual(V.iou((0, 0, 1, 1), (1, 0, 2, 1)), 0.0)        # touching edges
        self.assertAlmostEqual(V.iou((0, 0, 4, 4), (1, 1, 3, 3)), 4 / 16)

    def test_nms_removes_duplicates(self):
        boxes = [(10, 10, 50, 50), (12, 12, 52, 52), (100, 100, 140, 140), (11, 9, 49, 51)]
        scores = [0.9, 0.95, 0.8, 0.6]
        self.assertEqual(V.nms(boxes, scores, 0.5), [1, 2])

    def test_nms_threshold_and_ties(self):
        boxes = [(0, 0, 10, 10), (5, 0, 15, 10)]        # IoU = 50 / 150 = 1/3
        self.assertEqual(V.nms(boxes, [0.5, 0.5], 0.5), [0, 1])
        self.assertEqual(V.nms(boxes, [0.5, 0.5], 0.3), [0])
        self.assertEqual(V.nms([], [], 0.5), [])


if __name__ == "__main__":
    unittest.main()
