# Project 11: Robot vision, from pixels to a tiny CNN

You will build `vision.py`: the vision stack of a warehouse robot, written in plain Python with no image library. The robot's camera sees an aisle with shelves, a cardboard box, an orange crate, a green bin and the one thing it must find: a red box on the floor. You will first find it the classical way: colour thresholds, connected blobs, and the geometry that turns a pixel column into a steering angle. Then you will write convolution, the Sobel edge detector and max pooling, and put them together into a small convolutional neural network (CNN) with its own backward pass, which learns to recognise shapes. Last, you will write intersection over union and non-maximum suppression, the clean-up step every object detector uses.

**File you edit:** `vision.py` (Tasks 1–10).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/vision.py`, which draws the camera scenes and the shapes dataset.

Images are lists of rows, with row 0 at the top. A colour pixel is an `(r, g, b)` tuple of 0–255 integers; a grey image holds floats from 0 to 1.

## How to work

1. In the app, open this project's workspace and press **Run tests**. On a laptop, run `python3 check.py p11` from the `projects` folder. Every task fails at first. That is expected.
2. Work through the tasks in order. Replace each `raise NotImplementedError(...)` line with your code and run the tests again. Add `-v` on a laptop for details.
3. Try things by hand as you go. In the playground or a Python prompt: `from robolib.vision import render_scene`, then `img, info = render_scene(seed=1)` and `print(img[40][55], info)`. That pixel is on the red box.
4. Stuck for more than 20 minutes? Re-read the lesson section, work a 3x3 example on paper, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `to_gray`: weighted grey level (0.299 R + 0.587 G + 0.114 B) / 255 |
| 2 | 1 | `rgb_to_hsv` and `color_mask`: keep pixels in a hue band (which may wrap past 360) with enough saturation and brightness |
| 3 | 1 | `connected_components`: flood fill with 4-connectivity; area, bounding box and centroid of each blob, biggest first |
| 4 | 1 | `pixel_to_bearing`: the pinhole camera model, from image column to angle |
| 5 | 2 | `convolve2d`: slide a kernel over an image, with padding and stride |
| 6 | 2 | `sobel`: horizontal and vertical gradients and edge strength |
| 7 | 2 | `max_pool`: 2x2 windows, keep the largest value |
| 8 | 2 | `TinyCNN.forward`: convolution, ReLU, pooling, flatten, a dense layer and softmax |
| 9 | 2 | `TinyCNN.backward` and `train_step`: backpropagation through all of it, then gradient descent |
| 10 | 3 | `iou` and `nms`: remove duplicate detections of the same object |

## The demo

When all ten tasks pass, run:

```console
python3 p11_vision/demo.py --open
```

In the app, press **Run demo** in the workspace. It takes about a second.

The demo writes `p11_vision/out/vision_report.html`, which has four sections:

- **The red box under four lighting levels**, from dim (×0.55) to bright (×1.3). Your colour mask and blob finder locate it in all four scenes, and your bearing function says how far to turn. The same thresholds work in every scene because hue barely changes when the light gets dimmer or brighter. The orange crate and the cardboard box are ignored.
- **Sobel edges** of the first scene.
- **TinyCNN.** It is trained on 300 shapes (square outlines, plus signs and crosses at random positions, 8x8 pixels, with noise) and tested on 150 new ones. The report includes the loss curve, the four filters it learned and three test images.
- **Non-maximum suppression**, which turns seven overlapping detections into two.

| Model (reference solution) | Parameters | Test accuracy | Mistakes out of 150 |
|---|---|---|---|
| TinyCNN: 4 filters of 3x3, ReLU, 2x2 max pooling, dense layer | 151 | 0.987 | 2 |
| Softmax regression on the 64 raw pixels | 195 | 0.973 | 4 |

The CNN uses fewer parameters and makes half as many mistakes. Its filters slide over every position, so a shape is recognised wherever it appears. On a task this small the raw-pixel model is still close behind. Add `--solution` to see the finished report.

## Stretch goals

- **Distance from size.** The box is about 26 / distance pixels wide (see `render_scene`). Estimate the distance from the blob's width and compare with `info["dist"]`. How large is the error at 3.5 m?
- **Harder lighting.** Try `light=0.35`. Which test fails first: saturation or brightness? Can you fix it by normalising each pixel by its brightness before the mask?
- **Shift the shapes further.** Make 12x12 images where the shape can move further. Train both models again. Does the gap between the CNN and the raw-pixel model grow?
- **More filters.** Try 2, 4 and 8 filters. Plot test accuracy against parameter count.
- **A sliding-window detector.** Run TinyCNN on every 8x8 window of a larger image, keep windows with high confidence, and clean up with your `nms`. That is how detectors worked before YOLO.

## Portfolio angle

Few people have written a CNN's backward pass by hand. Put `vision.py` and the report on GitHub, with a README that explains the convolution backward step (the gradient of a filter is a convolution of the input with the upstream gradient). A fair résumé line: "Built a robot vision pipeline from scratch in Python: HSV segmentation, connected components and camera geometry for target bearing, plus a convolutional neural network with hand-written backpropagation (98.7% test accuracy) and non-maximum suppression."
