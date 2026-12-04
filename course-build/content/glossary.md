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
