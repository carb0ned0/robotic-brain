# Glossary. One term per line: the term, the unit id and the definition (markdown),
# separated by double colons. Lines starting with # are skipped. Sorted automatically.

accumulator :: m01 :: A variable that collects a result as a loop runs, such as a running total that starts at 0 and grows on each pass.
argument :: m01 :: A value you pass to a function when you call it. In `print("hi")`, the string `"hi"` is the argument.
assertion :: m01 :: A line such as `assert x > 0` that stops the program with an `AssertionError` if the condition is false. A quick way to check your assumptions.
attribute :: m01 :: A named value stored on an object, such as `robot.battery`.
boolean :: m01 :: The type of `True` and `False`, produced by comparisons such as `distance < 0.5`.
class :: m01 :: A blueprint for making objects. It defines the data each object holds and the methods it can run.
comment :: m01 :: Text after a `#` that Python ignores: notes for human readers.
constructor :: m01 :: The `__init__` method, which Python runs to set up each new object of a class.
CSV :: m01 :: Comma-separated values: a plain-text table where each line is a row and commas separate the columns. Python's `csv` module reads and writes it.
dataclass :: m01 :: A class made with the `@dataclass` decorator, which writes `__init__` and a readable printout for you from a list of fields.
debugger :: m01 :: A tool that pauses a running program so you can step through it line by line and inspect variables.
dictionary :: m01 :: A collection that maps keys to values, such as `{"name": "Rover", "battery": 87}`. You look values up by key: `d["name"]`.
docstring :: m01 :: A string at the start of a function, class or module that explains what it does. `help()` shows it.
exception :: m01 :: An error raised while a program runs, such as `ValueError` or `ZeroDivisionError`. Unless it is handled with `try` and `except`, it stops the program.
f-string :: m01 :: A string with an `f` before the opening quote, in which each `{expression}` is replaced by its value: `f"{x:.2f} m"`.
float :: m01 :: A number with a fractional part, such as `0.25`. Floats are stored in binary, so most decimal fractions are close approximations.
for loop :: m01 :: A loop that runs its body once for each item in a sequence: `for d in readings:`.
function :: m01 :: A named, reusable block of code that takes inputs (parameters) and can return a result.
Git :: m01 :: The most widely used version-control system. It records snapshots of a project so you can go back, compare versions and share work.
IDLE :: m01 :: The simple code editor that comes with Python. Press F5 to run the file you are editing.
index :: m01 :: The position of an item in a list or string, counting from 0. Negative indexes count from the end: `xs[-1]` is the last item.
inheritance :: m01 :: Making a new class from an existing one, so it gets the parent's attributes and methods and can add to or change them.
instance :: m01 :: One object made from a class. `Robot("Rover")` creates an instance of `Robot`.
integer :: m01 :: A whole number, such as `42` or `-3`. Python's `int` type has no size limit.
interactive prompt :: m01 :: The `>>>` prompt where Python runs each line as you type it. Also called the REPL (read, evaluate, print loop).
JSON :: m01 :: JavaScript Object Notation: a plain-text format for nested data (objects, lists, numbers and strings). Python's `json` module reads and writes it.
list :: m01 :: An ordered, changeable collection, such as `[0.8, 1.2, 0.5]`. Add items with `.append()` and read them by index.
list comprehension :: m01 :: A compact way to build a list from another sequence: `[d * 100 for d in readings if d > 0]`.
local variable :: m01 :: A variable created inside a function. It exists only while that function runs and cannot be seen outside it.
method :: m01 :: A function that belongs to a class and works on one object, such as `robot.forward(2.0)`.
module :: m01 :: A Python file whose functions, classes and variables other files can use with `import`.
moving average :: m01 :: A smoothing method that replaces each point with the mean of a few neighbouring readings. It trades a little delay for much less noise.
None :: m01 :: Python's value for "nothing here". A function without a `return` statement gives `None`.
parameter :: m01 :: A name in a function definition that receives an argument. In `def f(x):`, `x` is a parameter.
return value :: m01 :: The result a function hands back to its caller with `return`.
slice :: m01 :: Part of a sequence picked out with `start:stop`. `xs[1:4]` takes the items at indexes 1, 2 and 3.
standard library :: m01 :: The large set of modules that comes with every Python installation, such as `math`, `random`, `csv`, `json` and `unittest`.
string :: m01 :: Text, written in quotes: `"Rover"`. Strings cannot be changed in place; methods such as `.upper()` return new strings.
traceback :: m01 :: The error report Python prints when an exception is not handled. Read it from the bottom up: the last line names the error.
truthiness :: m01 :: Python's rule for using any value as a condition: `0`, `0.0`, `""`, `[]`, `{}` and `None` count as false, and most other values count as true.
tuple :: m01 :: An ordered collection that cannot be changed after it is made, such as a position `(x, y)`.
type :: m01 :: The kind of a value, which decides what you can do with it: `int`, `float`, `str`, `bool`, `list` and so on. `type(x)` tells you.
type hint :: m01 :: An optional note about the type a variable, parameter or return value should have, as in `def f(x: float) -> str:`. Python does not enforce it.
unit test :: m01 :: A small automated check that one piece of code gives the expected result. Python's `unittest` module runs them.
unpacking :: m01 :: Assigning the items of a sequence to several names at once: `x, y = (3, 4)`.
variable :: m01 :: A name that refers to a value: `speed = 0.5`. Assigning to it again makes the name refer to a new value.
version control :: m01 :: Software that keeps a history of changes to your files, so you can undo mistakes and work with others. Git is the usual choice.
while loop :: m01 :: A loop that repeats its body for as long as a condition stays true.
vector :: m02 :: An ordered list of numbers, such as a position (x, y) or a velocity. It has a length (its **norm**) and a direction.
norm :: m02 :: The length of a vector: the square root of the sum of its squared elements. Written ‖v‖.
unit vector :: m02 :: A vector of length 1, made by dividing a vector by its norm. It carries direction only.
dot product :: m02 :: Multiply matching elements of two vectors and add them up. Positive means roughly the same direction, zero means perpendicular, negative means opposite.
cross product (2-D) :: m02 :: The number a_x·b_y − a_y·b_x. Positive when b is counterclockwise (to the left) of a, negative when it is to the right.
cosine similarity :: m02 :: The cosine of the angle between two vectors, from −1 to 1. Used to compare embeddings in AI systems.
embedding :: m02 :: A vector of numbers that represents a word, sentence, image or observation, learned so that similar things point in similar directions.
radian :: m02 :: The natural unit of angle: a full turn is 2π radians, so 180° is π radians. Python's `math` functions use radians.
atan2 :: m02 :: `math.atan2(y, x)`: the angle of the vector (x, y), correct in all four quadrants. Note the order: y first.
angle wrapping :: m02 :: Bringing an angle into a standard range such as (−π, π], so that the difference between two headings is the short way round.
polar coordinates :: m02 :: A position given as a distance and a direction (range and bearing), as a lidar reports it. Convert with x = r·cos θ, y = r·sin θ.
matrix :: m02 :: A rectangular grid of numbers. Multiplying a vector by a matrix transforms it: rotates, stretches or projects it.
rotation matrix :: m02 :: The 2×2 matrix [[cos θ, −sin θ], [sin θ, cos θ]], which rotates a vector counterclockwise by θ. Its transpose is its inverse.
transpose :: m02 :: A matrix with its rows and columns swapped, written Aᵀ.
identity matrix :: m02 :: The matrix with ones on the diagonal and zeros elsewhere. It leaves every vector unchanged.
coordinate frame :: m02 :: An origin and a set of axes. The same point has different coordinates in different frames, such as the robot frame and the world frame.
pose :: m02 :: A robot's position and orientation, such as (x, y, θ) on a flat floor.
homogeneous coordinates :: m02 :: Writing a 2-D point as (x, y, 1), so that one 3×3 matrix can rotate and translate it at once.
transform :: m02 :: A matrix that converts coordinates from one frame to another. `T_a_b` takes coordinates in frame b to frame a.
derivative :: m02 :: The rate of change of a function: the slope of its graph at a point.
partial derivative :: m02 :: The rate of change of a function of several variables when only one of them changes.
gradient :: m02 :: The vector of all partial derivatives of a function. It points in the direction of steepest increase.
gradient descent :: m02 :: Minimizing a function by repeatedly stepping against the gradient: p ← p − η∇f(p). How neural networks are trained.
learning rate :: m02 :: The step size η in gradient descent. Too small is slow; too large overshoots and diverges.
local minimum :: m02 :: A point lower than everything near it, but not necessarily the lowest point overall.
probability distribution :: m02 :: A description of how likely each possible value of a random quantity is.
mean :: m02 :: The average value, μ.
variance :: m02 :: The average squared distance from the mean, σ². Its square root is the **standard deviation** σ.
Gaussian :: m02 :: The bell-shaped normal distribution, set by its mean and standard deviation. Sensor noise is often close to Gaussian.
conditional probability :: m02 :: P(A | B): the probability of A given that B is true. Usually not equal to P(B | A).
Bayes' rule :: m02 :: P(A | B) = P(B | A)·P(A) / P(B). How a robot updates a belief (the prior) with a measurement to get the posterior.
prior and posterior :: m02 :: The belief before a measurement (prior) and after it (posterior). The posterior becomes the next prior.
expected value :: m02 :: The probability-weighted average of a random quantity, used to compare uncertain choices.
sensor :: m03 :: A device that measures something about the robot or the world: encoders, IMUs, lidar, cameras, bump switches.
actuator :: m03 :: A device that makes something move or happen, such as a motor or a gripper.
encoder :: m03 :: A sensor that counts how far a wheel or joint has turned, in ticks.
IMU :: m03 :: Inertial measurement unit: an accelerometer and a gyroscope (sometimes a magnetometer) in one package.
gyroscope :: m03 :: A sensor that measures turning rate. Integrating it gives a heading that drifts slowly because of bias.
lidar :: m03 :: A laser sensor that measures distances in many directions, giving a scan of ranges and bearings.
ultrasonic sensor :: m03 :: A sensor that measures distance from the time an ultrasonic echo takes to return.
PWM :: m03 :: Pulse-width modulation: switching power on and off rapidly. The fraction of time it is on, the duty cycle, sets a motor's average voltage.
saturation :: m03 :: Clipping a command at an actuator's limit, such as a duty cycle beyond ±1.
noise and bias :: m03 :: Noise is random error that changes from reading to reading; bias is a constant offset. Averaging reduces noise but not bias.
control loop :: m03 :: The repeating cycle of sense, think and act that runs a robot, at a fixed rate.
latency :: m03 :: The delay between something happening in the world and the robot's response to it.
jitter :: m03 :: Variation in a loop's period from one pass to the next.
Euler integration :: m03 :: Simulating change over time with small steps: new value = old value + rate × dt.
differential drive :: m03 :: Two independently driven wheels on one axle. Equal speeds go straight; different speeds turn.
wheel base :: m03 :: The distance between the two drive wheels, b. The turn rate is ω = (v_R − v_L) / b.
non-holonomic :: m03 :: Unable to move in every direction directly. A differential-drive robot cannot slide sideways.
odometry :: m03 :: Estimating a robot's pose by adding up its wheel motions. Accurate in the short term; drifts without limit.
dead reckoning :: m03 :: Estimating position from a known start, speed, heading and time, without outside references.
calibration :: m03 :: Measuring and correcting systematic errors, such as a robot's true wheel radii and wheel base.

system design :: cap :: Deciding a system's requirements, parts, interfaces and failure responses before building it.
layered architecture :: cap :: Slow deliberative layers (what to do) above fast reactive layers (how to move now)
interface :: cap :: The agreed data, units and meaning that pass between two parts of a system.
error budget :: cap :: Sharing an allowed total error (such as the space either side of the robot) between the parts that cause it.
inflation (planning) :: cap :: Growing obstacles on the map by the robot's radius plus a margin, so paths keep their distance.
FMEA :: cap :: Failure modes and effects analysis: for each part, how it can fail, how that is detected and what to do.
fail safe :: cap :: Responding to a failure by stopping or waiting rather than guessing.
scenario suite :: cap :: A fixed set of test situations, each with a pass/fail check, used to evaluate the whole system.
range-bearing measurement :: cap :: A sensor reading of how far away a landmark is and at what angle to the robot's heading.
innovation :: cap :: The difference between a measurement and what the filter predicted it would be.
Mahalanobis gate :: cap :: Rejecting a measurement whose innovation is too surprising given the combined uncertainty (v^T S^-1 v above a threshold)
replanning :: cap :: Planning a new path from the current pose after discovering an obstacle that was not on the map.
Wilson score interval :: cap :: A confidence interval for a success rate that behaves well even at 0% or 100% and for small samples.
ablation :: cap :: Switching off one component and measuring the effect, to show what it contributes.
revolute vs prismatic joint :: m04 :: Revolute joints rotate (position is an angle); prismatic joints slide (position is a distance).
degrees of freedom (DOF) :: m04 :: The number of independent joints. A full 3-D pose needs 6.
joint space vs task space :: m04 :: Joint space is the joint angles (the configuration q); task space is where the hand is in the world.
redundant arm :: m04 :: An arm with more DOF than the task needs, such as a 7-joint arm, so one hand pose has many configurations.
repeatability vs accuracy :: m04 :: Repeatability: returning to the same taught point. Accuracy: reaching a commanded coordinate. Arms are usually much better at the first.
forward kinematics (FK) :: m04 :: Joint angles → hand position and orientation. Always exactly one answer.
chained transforms :: m04 :: T = T₁(θ₁) T₂(θ₂) … Tₙ(θₙ), multiplied from the base outwards.
DH parameters :: m04 :: Four numbers per joint (a, α, d, θ) describing how each link's frame sits on the last.
Jacobian :: m04 :: The matrix of partial derivatives of FK; maps joint speeds to hand speeds: ẋ = J q̇.
inverse kinematics (IK) :: m04 :: Target position → joint angles. Zero, one, several or infinitely many solutions.
law of cosines IK :: m04 :: Cos θ₂ = (x² + y² − l₁² − l₂²) / (2 l₁ l₂); then θ₁ = atan2(y, x) − atan2(l₂ sin θ₂, l₁ + l₂ cos θ₂).
Jacobian transpose IK :: m04 :: Q ← q + α Jᵀ e, gradient descent on the squared hand error.
damped least squares :: m04 :: Δq = Jᵀ (J Jᵀ + λ² I)⁻¹ e; damping keeps steps bounded near singularities.
singularity :: m04 :: A pose where det J = 0 and the hand loses a direction of motion (2-link: θ₂ = 0 or 180°).
Open loop vs closed loop :: m05 :: Open loop commands without measuring; closed loop measures the result and corrects the error.
P controller :: m05 :: U = Kₚ e. Faster with higher Kₚ, but overshoots on plants with inertia.
cascaded loops :: m05 :: Fast inner loops (current, velocity) inside slower outer loops (position, path).
derivative term :: m05 :: Brakes before the target and reduces overshoot, but amplifies noise.
discrete PID :: m05 :: Integral += e·dt; derivative = (e − e_prev)/dt; skip the derivative on the first call.
feedforward :: m05 :: Add the predictable part of the command directly (u = u_ff + PID); feedback fixes the rest.
Ziegler–Nichols :: m05 :: From the oscillation gain K_u and period T_u: Kₚ = 0.6K_u, Kᵢ = 1.2K_u/T_u, K_d = 0.075K_uT_u.
integral windup :: m05 :: The integral grows while the actuator is saturated, causing overshoot. Fix: stop integrating when saturated and pushing further.
derivative kick :: m05 :: A setpoint jump spikes de/dt. Fix: use −dy/dt, the derivative of the measurement.
derivative filter :: m05 :: D_f ← α d_f + (1 − α) d_new. Less noise, more delay.
cross-track error (CTE) :: m05 :: The signed sideways distance from the robot to the nearest point on the path.
pure pursuit :: m05 :: Steer along the arc through a lookahead point L ahead: κ = 2 y_R / L², ω = v κ.
bias vs noise :: m06 :: Bias: a systematic offset in the mean (fixed by calibration). Noise: random spread σ (reduced by averaging).
belief :: m06 :: The robot's probability distribution over possible states.
sensor model :: m06 :: P(z | x): how likely measurement z is if the true state is x.
motion model :: m06 :: P(x′ | x, u): where the robot may end up after command u. Each move adds variance.
Bayes filter :: m06 :: Repeat: predict (motion model spreads belief), then update (sensor model sharpens it).
Kalman gain :: m06 :: How much to trust the measurement over the prediction, from their variances. Between 0 and 1.
covariance matrix P :: m06 :: Variances on the diagonal; off-diagonal terms say how errors in different state variables are linked.
Extended Kalman Filter :: m06 :: Mean through the true nonlinear model; covariance through its Jacobian.
sensor fusion :: m06 :: One filter, one update per sensor (own H, R and rate). Odometry/IMU often drives predict, GPS drives update.
particle filter (MCL) :: m07 :: Belief as many sampled states. Predict (move with noise), weight (measurement likelihood), resample.
particle weight :: m07 :: The likelihood of the actual measurement if the robot were at that particle's pose.
low-variance resampling :: m07 :: Lay weights on a line, pick N evenly spaced points with one random offset.
effective sample size :: m07 :: N_eff = 1 / Σ wᵢ² (normalised weights). Resample when N_eff < N/2.
beam model :: m07 :: (1 − ε) Gaussian around the ray-cast range + ε uniform for random readings.
kidnapped robot problem :: m07 :: All particles suddenly wrong; fix by injecting random particles (as AMCL does).
occupancy grid :: m07 :: A grid of cells, each storing the probability that it is occupied.
log-odds :: m07 :: ℓ = ln(p/(1−p)); a binary Bayes update is ℓ ← ℓ + ℓ_meas. p = 1 − 1/(1 + e^ℓ).
Bresenham's line algorithm :: m07 :: Lists the grid cells along a line using integer steps only.
frontier :: m07 :: The boundary between known-free and unknown cells; exploring robots drive to frontiers.
OctoMap :: m07 :: A 3-D occupancy map stored in an octree, compact for large empty regions.
SLAM :: m07 :: Simultaneous localization and mapping: building a map while localizing in it.
scan matching (ICP) :: m07 :: Align a new scan with a previous scan or the map to estimate motion; slows drift.
loop closure :: m07 :: Recognising a previously visited place, adding an edge that corrects accumulated drift.
pose graph :: m07 :: Nodes are poses; edges are relative measurements with confidences, like springs.
graph optimisation :: m07 :: Least squares over all edges: min Σ ‖(xⱼ − xᵢ) − zᵢⱼ‖²_Ω. Solvers: g2o, GTSAM, Ceres.
graph :: m08 :: Nodes joined by edges, which may have costs. A grid map is a graph of free cells.
4- vs 8-connectivity :: m08 :: 4: up, down, left, right (cost 1). 8: also diagonals (cost √2).
breadth-first search :: m08 :: FIFO queue, explores in rings; complete, and optimal when all edges cost the same.
Dijkstra's algorithm :: m08 :: Priority queue by path cost g; optimal for non-negative edge costs. O(E log V).
lazy deletion :: m08 :: Push a new heap entry when a cost improves; skip stale entries when popped.
admissible heuristic :: m08 :: Never overestimates the remaining cost; makes A* optimal.
consistent heuristic :: m08 :: H(n) ≤ cost(n, n') + h(n') for every edge; each node is expanded at most once.
octile distance :: m08 :: max(Δx, Δy) + (√2 − 1)·min(Δx, Δy): exact on an empty 8-connected grid.
weighted A* :: m08 :: F = g + w·h with w > 1; faster, and the cost is at most w times the optimum.
costmap inflation :: m08 :: Grow obstacles by the robot's radius (plus a soft margin) so a point planner gives safe paths.
configuration space :: m08 :: All possible configurations of the robot; planning there treats the robot as a point.
RRT :: m08 :: Sample a point, extend the nearest tree node one step towards it if the segment is free. Probabilistically complete.
RRT* :: m08 :: RRT with best-parent choice and rewiring; converges to the optimal path.
path shortcutting :: m08 :: Jump from each point to the furthest later point in line of sight.
trapezoidal profile :: m08 :: Accelerate at a_max, cruise at v_max, brake at a_max. Triangle if L < v_max²/a_max.
Nav2 stack :: m08 :: Localize, global planner on a costmap, smoothing, local controller, recovery behaviours.
feature vector :: m09 :: The numbers describing one example, x = (x₁, …, xₙ).
label :: m09 :: The answer to predict: a number (regression) or a category (classification).
k-nearest neighbours :: m09 :: Predict by majority vote of the k closest training examples. No training; slow prediction.
standardization :: m09 :: (x − mean) / std per feature, with statistics from the training set only.
hyperparameter :: m09 :: A setting chosen by you, not learned from data, such as k in k-NN.
linear regression :: m09 :: Ŷ = w · x + b, fitted by minimizing mean squared error.
mean squared error :: m09 :: (1/N) Σ (ŷᵢ − yᵢ)². Punishes large errors heavily.
epoch :: m09 :: One full pass over the training data.
R² :: m09 :: 1 − MSE / Var(y): the fraction of variance explained. 1 = perfect, 0 = predicting the mean.
sigmoid :: m09 :: Σ(z) = 1 / (1 + e^(−z)); maps any number to (0, 1).
binary cross-entropy :: m09 :: −[y ln p̂ + (1 − y) ln(1 − p̂)], averaged. Gradient: (p̂ − y)·x.
confusion matrix :: m09 :: Counts of TP, FP, FN, TN (K × K for K classes).
precision :: m09 :: TP / (TP + FP): of the alarms, the fraction that were real.
recall :: m09 :: TP / (TP + FN): of the real cases, the fraction caught.
softmax :: m09 :: P̂ₖ = e^(zₖ) / Σⱼ e^(zⱼ); probabilities over K classes that sum to 1.
generalization :: m09 :: How well a model performs on new data from the conditions it will face.
underfitting vs overfitting :: m09 :: Too simple (high bias): both errors high. Too flexible (high variance): training low, validation high.
train / validation / test :: m09 :: Fit parameters / choose hyperparameters / final score, used once.
k-fold cross-validation :: m09 :: Train on k − 1 folds, validate on the last, rotate, average.
L2 regularization :: m09 :: Add λΣwⱼ² to the loss (ridge, weight decay) to shrink weights and smooth the model.
data leakage :: m09 :: Test information reaching training, such as near-duplicate frames on both sides of a split.
neuron :: m10 :: A = φ(w · x + b): a weighted sum plus bias, through an activation.
ReLU :: m10 :: max(0, z). The default hidden-layer activation.
layer :: m10 :: Φ(Wx + b) with W of shape (outputs × inputs); m(n + 1) parameters.
multi-layer perceptron :: m10 :: Layers stacked so each one's outputs feed the next; the forward pass computes them in order.
universal approximation :: m10 :: One hidden layer with enough units can approximate any continuous function (finding the weights is another matter).
computational graph :: m10 :: Operations as nodes and values flowing along edges, from inputs to the loss.
backpropagation :: m10 :: The chain rule from the loss backwards: each node multiplies the upstream gradient by its local derivative.
vanishing gradient :: m10 :: Gradients shrink through many layers (for example sigmoids); fixed by ReLU, initialization, residuals.
automatic differentiation :: m10 :: Record the forward computation as a graph; backward() applies each node's local derivative rule.
gradient accumulation :: m10 :: Backward rules use += so shared values sum their gradients.
tensors :: m10 :: Real libraries make each node a whole-array operation (such as matmul), run on GPUs.
Xavier / He initialization :: m10 :: Random weights with std 1/√(fan-in) (tanh) or √(2/fan-in) (ReLU).
mini-batch SGD :: m10 :: Gradient estimated on a random batch (32–512 examples); shuffle each epoch.
momentum :: m10 :: V ← βv + g; θ ← θ − ηv. Smooths zigzags, speeds up consistent directions.
Adam :: m10 :: Running averages of g and g², bias-corrected; step = η·m̂/(√ŝ + ε). The usual default.
early stopping :: m10 :: Keep the weights from the epoch with the best validation loss.
pixel coordinates :: m11 :: (u, v): column u across from the left, row v down from the top; code indexes img[v][u].
HSV :: m11 :: Hue (colour angle), saturation (strength of colour) and value (brightness); lighting mostly changes value.
colour mask :: m11 :: A binary image: 1 where a pixel passes a colour test.
connected component :: m11 :: A group of mask pixels that touch (4- or 8-connectivity), found by flood fill.
centroid :: m11 :: The mean pixel position of a blob; a stable estimate of where the object is.
pinhole model :: m11 :: U = cx − f·X/Z; light through one point projects the world onto the sensor.
camera calibration :: m11 :: Measuring f, the image centre and lens distortion, usually with a checkerboard.
convolution (in deep learning) :: m11 :: Slide a kernel over the input; each output is the sum of kernel weights × the patch under it (cross-correlation).
kernel / filter :: m11 :: A small grid of weights (often 3 × 3 × channels) slid over the image.
feature map :: m11 :: The output of one filter over the whole image: high where the image looks like the filter.
Sobel filters :: m11 :: 3 × 3 kernels that estimate horizontal and vertical brightness derivatives.
weight sharing :: m11 :: The same kernel is used at every position, so far fewer parameters are needed.
translation equivariance :: m11 :: Shift the input and the feature map shifts the same way.
max pooling :: m11 :: Keep the largest value in each block; halves the size and adds small shift invariance.
receptive field :: m11 :: The patch of the input that one output depends on; grows with depth.
ResNet skip connection :: m11 :: A block outputs x + F(x), letting gradients flow through very deep networks.
transfer learning :: m11 :: Start from a network pretrained on a large dataset and fine-tune it on your own.
object detection :: m11 :: Output a box, class and confidence score for each object in an image.
two-stage vs one-stage detector :: m11 :: Propose regions then classify (R-CNN family) vs predict boxes directly from a grid in one pass (YOLO).
IoU :: m11 :: Intersection area / union area of two boxes: 1 identical, 0 disjoint.
non-maximum suppression :: m11 :: Keep the best box, delete boxes overlapping it above a threshold, repeat.
average precision (AP) :: m11 :: Area under the precision–recall curve as the confidence threshold is lowered; mAP averages over classes.
semantic vs instance segmentation :: m11 :: A class for every pixel vs a separate mask for each object.
stereo depth :: m11 :: Z = f·B/d with baseline B and disparity d; the error grows with Z².
tracking by detection :: m11 :: Predict each track (Kalman), associate detections by IoU, update, create and delete tracks.
Vision Transformer (ViT) :: m11 :: Treats 16 × 16 image patches as tokens for a transformer.
CLIP :: m11 :: Image and text encoders trained together, enabling open-vocabulary classification by caption similarity.
domain shift :: m11 :: The deployment data differs from the training data, so accuracy drops.
token :: m12 :: An integer id for a piece of text (a character, subword or word) that a model reads.
subword tokenization :: m12 :: Frequent words are one token; rare words are split into frequent pieces.
byte-pair encoding (BPE) :: m12 :: Repeatedly merge the most frequent adjacent pair into a new token.
byte-level BPE :: m12 :: BPE starting from the 256 byte values, so any text can be encoded.
context window :: m12 :: The maximum number of tokens a model can see at once.
embedding table :: m12 :: A V × d matrix of learned vectors; token id i selects row i.
one-hot vector :: m12 :: All zeros except a 1 at the token's index; one-hot × E equals an embedding lookup.
distributional hypothesis :: m12 :: Words in similar contexts have similar meanings (Firth, 1957).
language model :: m12 :: A model of P(next token | previous tokens).
autoregressive generation :: m12 :: Sample a token, append it to the input, repeat.
bigram model :: m12 :: Predicts the next token from only the previous one, using counts.
smoothing :: m12 :: Adding a small count to every possibility so no probability is exactly zero.
cross-entropy (language modelling) :: m12 :: Mean of −log P(true next token): lower is better.
perplexity :: m12 :: E^cross-entropy: the effective number of choices per token; a uniform guess gives V.
temperature :: m12 :: Divide logits by τ before the softmax: τ < 1 sharpens, τ > 1 flattens.
top-k / top-p sampling :: m12 :: Keep only the k most likely tokens, or the smallest set with total probability p.
greedy decoding :: m12 :: Always pick the most likely token; deterministic but prone to loops.
data sparsity :: m12 :: Most long contexts never occur in training, so counting cannot estimate them.
teacher forcing :: m12 :: Training on the true previous tokens; targets are inputs shifted by one.
attention :: m12 :: Softmax(QKᵀ/√d)·V: each token's output is a weighted average of values.
query, key, value :: m12 :: Learned linear maps of each token: what it seeks, what it offers to be matched, what it passes on.
causal mask :: m12 :: Removes scores for later positions so a token only attends to itself and earlier tokens.
multi-head attention :: m12 :: Several smaller attentions in parallel, joined and mixed by W_O.
induction head :: m12 :: An attention pattern that finds an earlier occurrence of the current token and copies what followed.
positional encoding :: m12 :: Added information about position: learned, sinusoidal or rotary (RoPE).
transformer block :: m12 :: X + Attention(LayerNorm(x)), then x + MLP(LayerNorm(x)).
layer normalisation :: m12 :: Rescale each token vector to mean 0, variance 1, then a learned scale and shift.
KV cache :: m12 :: Store earlier tokens' keys and values during generation so only the new token is computed.
pretraining :: m12 :: Next-token prediction on trillions of tokens of diverse text.
scaling laws :: m12 :: Loss falls as a smooth power law in parameters, data and compute.
supervised fine-tuning (SFT) :: m12 :: Training on example prompts and ideal answers to teach assistant behaviour.
RLHF :: m12 :: Train a reward model on human preferences, then optimise the LLM with RL to score well.
DPO :: m12 :: Direct preference optimisation: raise preferred answers' probability relative to rejected ones without a separate RL loop.
Bradley–Terry model :: m12 :: P(A preferred over B) = σ(r(A) − r(B)).
reward hacking :: m12 :: The policy exploits flaws in the reward model instead of truly improving.
reasoning model :: m12 :: An LLM trained with RL on checkable problems to think step by step before answering.
quantisation :: m12 :: Storing weights in 8 or 4 bits to cut memory and speed up inference.
hallucination :: m12 :: Fluent but false output, because training rewards plausibility rather than truth.
system message :: m13 :: Standing instructions from the developer: role, rules, format, tools.
few-shot prompting :: m13 :: Including a few example inputs and ideal outputs in the prompt.
structured output :: m13 :: Asking for (or constraining to) JSON that matches a schema, so a program can use it.
prompt caching :: m13 :: Reusing the processing of a long, unchanging prompt prefix at a lower price.
prompt injection :: m13 :: Instructions hidden in documents or user text that try to override the system prompt.
retrieval :: m13 :: Finding the passages most likely to contain the answer, so the model sees only relevant text.
inverted index :: m13 :: For each word, the list of documents containing it; makes keyword search fast.
IDF :: m13 :: Inverse document frequency: rare terms weigh more; log(1 + (N − n + 0.5)/(n + 0.5)) in BM25.
BM25 :: m13 :: Keyword ranking with saturating term frequency, IDF and document-length normalisation (k₁ ≈ 1.5, b ≈ 0.75).
embedding model :: m13 :: A network that maps text to a vector so that similar meanings have similar directions.
cosine similarity search :: m13 :: Rank documents by the cosine between their embedding and the query's.
approximate nearest neighbour (ANN) :: m13 :: Index structures such as HNSW that find near-best vectors very fast.
chunking :: m13 :: Splitting documents into retrievable pieces at sentence or section boundaries, with overlap and titles.
hybrid search :: m13 :: Combining keyword and vector search to get exact matches and paraphrase tolerance.
reciprocal rank fusion :: m13 :: Score = Σ 1/(k + rank) across rankings, with k ≈ 60.
re-ranker :: m13 :: A slower, more accurate model that re-scores the top candidates from a first-stage search.
RAG :: m13 :: Retrieval-augmented generation: retrieve relevant chunks, put them in the prompt as sources, generate a cited answer.
grounding check :: m13 :: Verifying that an answer's claims (for example its numbers) appear in the sources it cites.
query rewriting :: m13 :: Turning a conversational question into a standalone search query, or several variants.
cross-encoder re-ranker :: m13 :: A model that reads question and chunk together to re-score a short list of candidates.
metadata filter :: m13 :: Restricting retrieval by fields such as model, version, language or date.
long context vs RAG :: m13 :: Long prompts suit small fixed documents; RAG scales and cuts cost per question.
test set (LLM) :: m13 :: Labelled questions with real phrasing, known answers, unanswerable and adversarial cases.
recall@k :: m13 :: Fraction of questions with a gold item in the top k retrieved.
mean reciprocal rank (MRR) :: m13 :: Average of 1/(rank of first relevant result); 0 if missing.
token F1 :: m13 :: Word-overlap F1 between answer and reference; cheap but rewards wording over correctness.
McNemar's test :: m13 :: Paired comparison of two systems using only the questions where they disagree.
LLM-as-judge :: m13 :: Using a strong model with a rubric to grade answers; must be validated against humans.
Cohen's kappa :: m13 :: Agreement corrected for chance: (observed − chance) / (1 − chance).
regression evaluation :: m13 :: Running the test set in CI on every change to prompt, model or retrieval.
agent :: m14 :: A language model in a loop with tools: it requests tool calls, your code runs them, until it gives an answer.
tool :: m14 :: A function the model may ask your program to run, described by a name, a description and an input schema.
tool call (tool_use) :: m14 :: A block in the model's reply naming a tool and its arguments.
tool result (tool_result) :: m14 :: Your program's answer to a tool call, sent back in the next user message.
agent loop :: m14 :: Ask the model, run its tool calls, append the results, repeat until no tool call.
workflow :: m14 :: An LLM application whose steps are fixed by code; the model fills in each step.
step limit :: m14 :: A maximum number of loop iterations, so a confused agent cannot run forever.
layered robot architecture :: m14 :: Agent picks skills; planners, controllers and safety systems do the moving.
SayCan / Code as Policies :: m14 :: 2022 systems where an LLM chose among robot skills or wrote programs calling them.
tool definition :: m14 :: Name, description and input_schema (JSON Schema) describing a tool to the model.
JSON Schema :: m14 :: A standard for describing JSON data: types, required fields, enums, ranges.
enum :: m14 :: A schema keyword limiting a value to a fixed list of choices.
strict tool use :: m14 :: An API option that guarantees tool arguments match the schema exactly.
validation :: m14 :: Checking a tool call's arguments against the schema before running it.
is_error tool result :: m14 :: A tool_result flagged as an error, with a message the model can act on.
skill (vs actuator) :: m14 :: A high-level, tested action like move_to, rather than raw motor commands.
least privilege :: m14 :: Expose only the tools a task needs.
idempotent tool :: m14 :: Calling it twice has the same effect as calling it once; safe to retry.
parallel tool calls :: m14 :: Several tool_use blocks in one reply; all results return in one message.
Model Context Protocol (MCP) :: m14 :: An open standard for exposing tools and data to any compatible AI application.
ReAct :: m14 :: Reason, act, observe, repeat: one tool call at a time with the latest information.
plan-and-execute :: m14 :: Write a full plan, carry it out, replan when a step fails.
dry run :: m14 :: Executing a plan on a copy of the world model to find problems before acting.
working memory :: m14 :: The agent's context window: the conversation so far.
scratchpad :: m14 :: Notes the agent keeps about its plan and progress during a task.
episodic memory :: m14 :: Records of past runs, searched when relevant.
semantic memory :: m14 :: Facts about the world stored as documents or notes and retrieved by search.
compaction :: m14 :: Replacing old conversation turns with a summary to save context.
orchestrator-worker :: m14 :: One agent splits a task and hands parts to subagents with their own contexts.
guardrail (guard) :: m14 :: Code run before every tool call that allows, blocks with a reason, or asks a human.
loop detection :: m14 :: Stopping when the same call repeats several times in a row.
human in the loop :: m14 :: A person approves high-impact actions before they happen.
shadow mode :: m14 :: The agent proposes actions; humans carry them out while trust is built.
indirect prompt injection :: m14 :: Instructions hidden in text the agent reads through tools (documents, labels, pages).
safety-rated system :: m14 :: Certified hardware and firmware (e-stops, safety lidars) that work independently of other software.
pass^k :: m14 :: Probability that all k attempts succeed: a measure of reliability.
pass@k :: m14 :: Probability that at least one of k attempts succeeds: a measure of capability.
red-teaming :: m14 :: Deliberately designing tests and attacks to break a system before others do.
reinforcement learning :: m15 :: Learning behaviour by trial and error from rewards, not from labelled correct answers.
agent / environment :: m15 :: The decision-maker, and everything it interacts with (including the robot's body).
state :: m15 :: The information the agent uses to choose an action.
reward :: m15 :: A number the environment returns after each step, saying how good that step was.
episode :: m15 :: One run from a start state until the task ends.
Markov decision process (MDP) :: m15 :: States, actions, transition probabilities, rewards and a discount factor.
Markov property :: m15 :: The next state depends only on the current state and action, not on the history.
return :: m15 :: The discounted sum of future rewards, G = r1 + γr2 + γ²r3 + ...
discount factor γ :: m15 :: A number between 0 and 1 that makes later rewards count less; looks about 1/(1−γ) steps ahead.
policy :: m15 :: The agent's behaviour: a map from states to actions, or to action probabilities.
credit assignment :: m15 :: Working out which earlier actions caused a later reward.
sparse vs shaped reward :: m15 :: Reward only at the end, versus hints along the way.
potential-based shaping :: m15 :: Bonuses of the form γΦ(s') − Φ(s); they speed up learning without changing the best policy.
Model (in RL) :: m15 :: The transition probabilities P(s' | s, a) and the rewards: how the world responds to actions.
state value V(s) :: m15 :: Expected return from state s when following a given policy.
action value Q(s, a) :: m15 :: Expected return when taking action a in state s, then following the policy.
Bellman equation :: m15 :: V(s) = Σ P(s'|s,a) [r + γV(s')]: a state's value from its successors' values.
policy evaluation :: m15 :: Computing V for a fixed policy by repeated Bellman sweeps.
Bellman optimality equation :: m15 :: V*(s) = max over a of Σ P(s'|s,a) [r + γV*(s')].
value iteration :: m15 :: Repeating the Bellman optimality update until the values converge.
greedy policy :: m15 :: In each state, choose the action with the highest action value.
policy iteration :: m15 :: Alternate full policy evaluation and greedy improvement until the policy stops changing.
contraction :: m15 :: Each Bellman sweep shrinks the largest error by at least a factor γ, so values converge.
curse of dimensionality :: m15 :: The number of states grows exponentially with the number of state variables.
POMDP :: m15 :: A partially observable MDP: the agent cannot see the state directly and must act on beliefs.
model-free RL :: m15 :: Learning a policy or values from experience, without knowing the transition probabilities.
temporal-difference (TD) learning :: m15 :: Updating an estimate after every step towards a target that uses the next state's estimate.
bootstrapping :: m15 :: Updating an estimate using other estimates (as TD does), instead of waiting for the full return.
TD error :: m15 :: R + γ·V(s′) − V(s): how much better or worse a step went than expected.
Q-learning :: m15 :: Off-policy TD control: Q(s,a) ← Q(s,a) + α[r + γ max Q(s′,·) − Q(s,a)].
learning rate α :: m15 :: The fraction of the TD error added to the estimate at each update.
ε-greedy :: m15 :: With probability ε act randomly, otherwise take the action with the highest Q.
exploration vs exploitation :: m15 :: Trying new actions to learn more, versus using what is already known.
SARSA :: m15 :: On-policy TD control: the target uses the next action actually taken.
on-policy vs off-policy :: m15 :: Learning about the policy being followed, versus about a different (e.g. greedy) policy.
Monte Carlo method :: m15 :: Learning from complete returns at the end of each episode.
DQN :: m15 :: Deep Q-Network: Q-learning with a neural network, experience replay and a target network.
experience replay :: m15 :: Storing transitions and training on random batches from the store.
sample efficiency :: m15 :: How much experience a method needs to learn a good policy.
policy gradient :: m15 :: Improving a parameterised policy by gradient ascent on its expected return.
policy gradient theorem :: m15 :: ∇J = E[Σ ∇log π(a_t|s_t) · G_t]: the gradient can be estimated from episodes.
REINFORCE :: m15 :: Monte Carlo policy gradient: run an episode, weight each action's ∇log π by its return, take a step.
baseline :: m15 :: A value subtracted from the return (e.g. the average) to reduce gradient variance.
advantage :: m15 :: How much better an action was than expected: A = Q(s,a) − V(s), often estimated with a TD error.
actor-critic :: m15 :: A policy (actor) trained together with a value function (critic) that judges its actions.
PPO :: m15 :: Proximal policy optimisation: policy gradient with clipped updates that stop the policy changing too much at once.
SAC :: m15 :: Soft actor-critic: off-policy actor-critic with a replay buffer and an entropy bonus for exploration.
reality gap :: m15 :: Differences between simulation and the real world that make simulated policies fail on hardware.
domain randomisation :: m15 :: Training across randomised simulator settings so the policy is robust to the real ones.
system identification :: m15 :: Measuring a real system's parameters to make a model or simulator match it.
Cart-pole :: m15 :: The classic benchmark: balance a pole on a cart by pushing left or right.
safe RL :: m15 :: Reinforcement learning with constraints that must not be violated, during learning and after.
imitation learning :: m16 :: Learning a policy from demonstrations of the task.
behaviour cloning :: m16 :: Supervised learning from observations to the demonstrator's actions.
privileged teacher :: m16 :: An expert controller that uses information (e.g. the true simulator state) the learner cannot see.
distribution shift (imitation) :: m16 :: The learner visits states unlike the expert's training states, so its errors compound.
compounding errors :: m16 :: Each mistake leads to less familiar states and bigger mistakes; worst case cost grows like εT².
DART :: m16 :: Noise injection: execute noisy actions while recording the expert's clean corrections.
DAgger :: m16 :: Dataset aggregation: label the learner's visited states with expert actions, add them, retrain, repeat.
intervention data :: m16 :: Corrections recorded when a human takes over from the robot.
multimodal demonstrations :: m16 :: Several different valid ways to do the task; regression averages them.
Diffusion Policy :: m16 :: A policy that generates action sequences by denoising, so it can represent several modes.
action chunking :: m16 :: Predicting and executing a sequence of future actions at once (ACT).
teleoperation :: m16 :: A person controls the robot remotely to give demonstrations.
kinesthetic teaching :: m16 :: Guiding a robot by hand to demonstrate a task.
vision-language-action model (VLA) :: m16 :: A model that maps camera images and a language instruction to robot actions, built on a pretrained vision-language model.
RT-2 :: m16 :: Google's 2023 VLA that output actions as text tokens and transferred web knowledge to robot control.
Open X-Embodiment :: m16 :: A 2023 dataset of about a million episodes from 22 robot types, pooled across many labs.
cross-embodiment learning :: m16 :: Training one policy on data from several robot types.
action tokenisation :: m16 :: Turning continuous actions into discrete tokens (e.g. 256 bins per dimension) so a language model can output them.
flow matching / diffusion action head :: m16 :: A continuous action head that generates smooth action chunks from noise.
world model :: m16 :: A learned model that predicts the next state or image given the current one and an action.
model-predictive control (MPC) :: m16 :: At each step, plan a sequence with a model, execute the first action, and replan.
random shooting :: m16 :: Planning by sampling many random action sequences and keeping the best under the model.
video world model :: m16 :: A large generative model that predicts future video frames given actions; used for data generation and policy evaluation.
fine-tuning a VLA :: m16 :: Adapting a pretrained generalist model to a specific robot and task with a few hundred demonstrations.
task planner :: m16 :: The component that turns an instruction into a sequence of skills; often a language model.
skill library :: m16 :: The robot's set of reliable actions (pick, place, move_to) that a planner can call.
grounding :: m16 :: Connecting words to what is actually in the robot's world and what it can actually do.
SayCan :: m16 :: Choosing the next skill by multiplying the language model's usefulness score by the skill's success probability.
affordance :: m16 :: What actions are possible for the robot in the current state.
Inner Monologue :: m16 :: Feeding success detection and scene descriptions back to the language model after each step.
Code as Policies :: m16 :: A language model writes programs that call the robot's API.
static check :: m16 :: Inspecting code without running it (e.g. with Python's ast module).
clarifying question :: m16 :: Asking the user to resolve an ambiguous instruction instead of guessing.
hallucinated object :: m16 :: An object the model refers to that does not exist in the scene.
ROS 2 :: m16 :: A set of libraries, tools and conventions for building robot software as a graph of communicating nodes.
node :: m16 :: A small program in a ROS graph with one job.
topic :: m16 :: A named stream of typed messages from publishers to any number of subscribers.
service :: m16 :: A request–reply call between nodes.
action :: m16 :: A long-running request with progress feedback and cancellation.
tf2 :: m16 :: The ROS library that tracks coordinate frames over time and transforms data between them.
launch file :: m16 :: A script that starts several nodes with their parameters and topic remappings.
rosbag :: m16 :: A tool to record and replay ROS messages.
RViz :: m16 :: The ROS visualisation tool for sensor data, frames and plans.
Nav2 :: m16 :: The ROS 2 navigation stack: maps, localization, planning and control.
MoveIt :: m16 :: The ROS motion-planning framework for robot arms.
DDS / QoS :: m16 :: The middleware under ROS 2, and its delivery settings (reliable or best effort, history depth).
LTS distribution :: m16 :: A ROS 2 release with five years of support, released every other May.
