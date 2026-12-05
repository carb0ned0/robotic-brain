## m01

Every robot, from a vacuum cleaner to a Mars rover, is a computer running code. This module teaches you to write that code in Python, starting from the very first line. Python is the language most robotics teams use for prototyping, for many ROS 2 nodes and for nearly all machine learning. By the end you will write, run, debug and test real programs with confidence.

**You will learn**

- How to run Python, use the interactive prompt and write programs in files
- Values, variables, strings and arithmetic, and how to make decisions and repeat actions with loops
- How to organise code into functions, and data into lists and dictionaries
- How to model things, like a robot, as classes and objects, and split programs into modules
- How to read error messages, handle files and write automated tests, which is how professionals stay sane

**You will build**

Project 1, *Robot toolkit warm-up*: a set of small robot utilities (battery maths, obstacle checks, smoothing), a `Robot` class that tracks its own position, and a sensor-log parser that draws your first chart. Every task comes with tests, so you always know when you are done.

::: career
Python appears in most robotics, machine learning and AI engineering job ads. Testing habits, which you start here, are one of the clearest signals of a professional engineer.
:::

**Read later, when you are online:** the official Python tutorial at docs.python.org; *Automate the Boring Stuff with Python* by Al Sweigart (free to read online); *Python Crash Course* by Eric Matthes.

## m02

Robots live in space and time, and AI systems live in numbers. The maths that connects them is smaller than people fear: vectors to say where things are, trigonometry and matrices to turn and move them, derivatives to see how things change, and probability to deal with noise. This module teaches each idea through code, so the symbols always have something concrete behind them.

**You will learn**

- Vectors: positions, directions, lengths, dot products and the cosine similarity that powers AI search
- Angles, sine, cosine, `atan2` and rotation, including the bug everyone hits with angle wrapping
- Matrices and coordinate frames: how a robot converts "1 metre ahead of me" into a map position
- Derivatives, gradients and the chain rule, and gradient descent, the engine of machine learning
- Probability: distributions, the Gaussian, expectation and Bayes' rule

**You will build**

Project 2, *robomath*: your own maths library (vectors, rotations, transforms, numerical gradients, Gaussian statistics and a Bayes update), fully tested. Two labs let you rotate coordinate frames and roll a ball down a loss surface.

::: career
Interviewers for robotics and ML roles often ask you to reason about frames, rotations and gradients at a whiteboard. If you can explain them with code, you stand out.
:::

**Read later:** *Mathematics for Machine Learning* by Deisenroth, Faisal and Ong (free PDF); 3Blue1Brown's *Essence of Linear Algebra* and *Essence of Calculus* video series; *Introduction to Probability* by Blitzstein and Hwang.

## m03

What actually is a robot? A body with sensors that measure the world, actuators that change it, and a loop of code in between that runs many times a second. This module opens the box: what each common sensor really measures (and how it lies), how motors are driven, why timing matters, and how a two-wheeled robot turns wheel speeds into motion.

**You will learn**

- Encoders, IMUs, lidar, cameras, GPS and ultrasonic sensors: what they measure, their noise and their failure modes
- Motors, servos and drivers, and the difference between commanding speed and commanding force
- The sense, think, act loop; loop rates; simulating time in small steps
- Differential-drive kinematics and odometry, and why dead reckoning always drifts

**You will build**

Project 3: a differential-drive robot simulator with noisy wheels, an odometry estimator, and a drift report drawn as an HTML chart. A lab lets you drive a robot by setting each wheel speed.

::: career
"Sense, plan, act", odometry and sensor trade-offs are day-one vocabulary for robotics software, field and test engineers.
:::

**Read later:** *Introduction to Autonomous Mobile Robots* by Siegwart, Nourbakhsh and Scaramuzza; *Modern Robotics* by Kevin Lynch and Frank Park (free PDF and video lectures).

## m04

Robot arms build cars, pack parcels and assist surgeons. Every arm faces the same two questions. Given my joint angles, where is my hand? That is forward kinematics. Given where I want my hand, what angles do I need? That is inverse kinematics, and it is harder and more interesting. You will answer both with geometry and code.

**You will learn**

- Links, joints, degrees of freedom, workspace and joint limits
- Forward kinematics for planar arms by chaining transforms, and a first look at Denavit–Hartenberg parameters
- Inverse kinematics two ways: the exact geometric solution, and the numerical Jacobian method that works for any arm
- Singularities, multiple solutions and why some targets cannot be reached

**You will build**

Project 4: an arm kinematics library and an arm that traces shapes (a square, a circle, your initials) by solving inverse kinematics point by point. A lab lets you drag the arm or click a target.

::: career
Manipulation is one of the most active areas of robot learning. Kinematics and Jacobians are core interview topics for manipulation, controls and simulation roles.
:::

**Read later:** *Modern Robotics* by Lynch and Park, chapters 4 to 6; *Robotics, Vision and Control* by Peter Corke.

## m05

Telling a motor "go at half speed" does not make a robot go at half speed: friction, slopes, battery voltage and load all get in the way. Control is the art of measuring what actually happened and correcting, many times a second. The PID controller you build here runs in drones, thermostats, cruise control and countless industrial machines.

**You will learn**

- Open-loop versus closed-loop control, and proportional control
- The integral and derivative terms: what each fixes and what each breaks
- Tuning by experiment, integral windup, actuator saturation, derivative kick and noisy sensors
- Steering along a path with pure pursuit, and measuring cross-track error

**You will build**

Project 5: a PID controller with anti-windup, tuned on a simulated motor, then a robot that follows a winding path using pure pursuit. The PID lab lets you feel what each gain does.

::: career
Controls engineers are in short supply. Even outside controls roles, "how would you tune a PID?" is a classic robotics interview question.
:::

**Read later:** *Feedback Systems* by Åström and Murray (free online); Brian Douglas's control videos; Tim Wescott's article *PID Without a PhD*.

## m06

Every sensor lies a little, and every motion is a little off. A robot that trusts any single reading will crash. State estimation is how robots combine imperfect predictions with imperfect measurements into a belief that is better than either. It is the most elegant idea in robotics, and the Kalman filter is its most famous form.

**You will learn**

- Noise models, belief as a probability distribution, and why uncertainty must be tracked rather than ignored
- The Bayes filter: predict, then update, shown on a robot in a corridor
- The one-dimensional Kalman filter and the meaning of the Kalman gain
- Multi-dimensional Kalman filters, constant-velocity models, the Extended Kalman Filter idea, and fusing odometry with GPS

**You will build**

Project 6: a Kalman filter that fuses drifting wheel odometry with noisy GPS, with a report showing how much more accurate the fused estimate is. Two labs let you watch a Bayes filter and a Kalman filter at work.

::: career
Sensor fusion and Kalman filtering are core skills for autonomy, perception and navigation roles in self-driving cars, drones and mobile robots.
:::

**Read later:** *Probabilistic Robotics* by Thrun, Burgard and Fox; *Kalman and Bayesian Filters in Python* by Roger Labbe (free online book).

## m07

"Where am I?" is the question a mobile robot asks most. With a map and a lidar, a particle filter can answer it by keeping hundreds of guesses and letting the evidence weed out the wrong ones. Without a map, the robot must build one while locating itself in it: simultaneous localization and mapping, or SLAM.

**You will learn**

- Particle filters: sampling, weighting by likelihood, resampling, and why they cope with "I could be in two places"
- Occupancy grid mapping with log-odds and lidar ray casting
- The SLAM problem, loop closure, graph-based SLAM, and what modern SLAM systems do

**You will build**

Project 7: Monte Carlo localization for a robot with a simulated lidar in a known map, plus an occupancy grid mapper that turns lidar scans into a map. Two labs show particles converging and a map being carved out.

::: career
Localization and mapping engineers work on warehouse robots, robot vacuums, drones and AR headsets. Particle filters are a favourite interview whiteboard topic.
:::

**Read later:** *Probabilistic Robotics* (chapters on Monte Carlo localization and occupancy grids); Cyrill Stachniss's SLAM lectures.

## m08

Knowing where you are is half the job. The other half is getting where you want to go without hitting anything. Planning algorithms search for a path through a map, and trajectory generation turns that path into something motors can actually follow.

**You will learn**

- Maps as graphs; breadth-first search and Dijkstra's algorithm
- A*, admissible heuristics, and why A* is the industry's workhorse
- Configuration space, sampling-based planners (RRT and RRT*), path smoothing and velocity profiles

**You will build**

Project 8: a complete navigation stack. Load a map, plan with A*, smooth the path and follow it with your pure-pursuit controller from Module 5. The planner lab lets you paint obstacles and race four algorithms.

::: career
Planning is central to autonomy roles, and graph search is one of the most common coding interview topics in all of software engineering.
:::

**Read later:** *Planning Algorithms* by Steven LaValle (free online); Amit Patel's *Introduction to A** at Red Blob Games.

## m09

Some behaviour is too complicated to program by hand: recognising a pedestrian, predicting when a battery will die, judging whether terrain is slippery. Machine learning lets the computer find the rule from examples. Here you build the core ideas yourself, so later tools never feel like magic.

**You will learn**

- Supervised, unsupervised and reinforcement learning; features, labels and datasets
- Linear regression, loss functions and gradient descent
- Logistic regression, decision boundaries, and metrics such as precision, recall and the confusion matrix
- Overfitting, train, validation and test splits, cross-validation and regularization

**You will build**

Project 9: regression and classification from scratch on robot sensor data, such as predicting battery drain and recognising terrain from vibration readings, with an honest evaluation report. The fitting lab shows a model learning in real time.

::: career
These fundamentals come up in every machine learning interview, and they let you judge when ML is the right tool and when it is not.
:::

**Read later:** *An Introduction to Statistical Learning* by James, Witten, Hastie and Tibshirani (free PDF); Andrew Ng's Machine Learning Specialization; *Hands-On Machine Learning* by Aurélien Géron.

## m10

Neural networks are the building blocks of modern AI: perception, language models and robot policies. They are just functions with many adjustable numbers, trained by gradient descent with backpropagation. You will build an automatic differentiation engine from scratch, which is the core of PyTorch and similar libraries, and then train networks with it.

**You will learn**

- Neurons, activation functions, layers and the forward pass
- Backpropagation as the chain rule on a computational graph
- How automatic differentiation works, by writing one
- Initialization, learning rates, mini-batches, momentum, Adam and gradient checking

**You will build**

Project 10: your own autograd engine and a multi-layer perceptron trained to classify lidar scans as "obstacle ahead" or "clear". The playground lab trains a network live in the page.

::: career
Understanding backprop from first principles is what separates people who can debug a model from people who can only run one.
:::

**Read later:** *Neural Networks and Deep Learning* by Michael Nielsen (free online); Andrej Karpathy's *Neural Networks: Zero to Hero* videos; *Dive into Deep Learning* (free at d2l.ai).

## m11

Cameras are cheap, rich sensors, but an image is only a grid of numbers until code makes sense of it. You will start with simple, reliable techniques such as colour thresholding, which still ship in real robots, then build convolutions and a small convolutional neural network, and finally tour modern perception models.

**You will learn**

- Pixels, colour spaces, thresholding, masks and finding blobs
- Convolution, image filters, edges, pooling and feature maps
- How CNNs learn their own filters, and how to train one
- Detection, segmentation, depth estimation, vision transformers and vision foundation models

**You will build**

Project 11: a "find the red box" vision pipeline that tells the robot where to drive, and a tiny CNN that recognises shapes in simulated camera images. The convolution lab lets you draw and filter images.

::: career
Perception engineers are among the most hired roles in autonomy. Classic vision skills plus CNN fundamentals are a strong base.
:::

**Read later:** *Computer Vision: Algorithms and Applications* by Richard Szeliski (free PDF); Stanford CS231n course notes.

## m12

Large language models can write, reason, plan and even control robots. Underneath, they predict the next piece of text using an architecture called the transformer. In this module you build one, a tiny one, from scratch: a tokenizer, embeddings, attention and a training loop. Then you learn how the giant ones are trained and where they fail.

**You will learn**

- Tokenization (byte-pair encoding) and embeddings
- Language modelling: next-token prediction, cross-entropy loss, temperature and sampling
- Self-attention, multi-head attention, positional information, residual connections and the transformer block
- Pretraining, scaling, fine-tuning, reinforcement learning from feedback, reasoning models, and why models hallucinate

**You will build**

Project 12: a byte-pair-encoding tokenizer and a tiny GPT trained on robot commands, built on a small matrix-level autograd engine you write yourself. Two labs show tokenization, sampling and attention patterns.

::: career
Knowing how LLMs work inside is rare and valuable, even for engineers who will mostly use them through an API.
:::

**Read later:** *The Illustrated Transformer* by Jay Alammar; the paper *Attention Is All You Need* (Vaswani et al., 2017); *Build a Large Language Model (From Scratch)* by Sebastian Raschka; Andrej Karpathy's *Let's build GPT* video.

## m13

Using an LLM well is a skill. Good prompts are specific, give context and examples, and ask for output a program can parse. And when a model needs facts it was never trained on, such as your robot's manual, you give it the right text at the right moment: retrieval-augmented generation, or RAG. You will build the search part from scratch and learn to measure whether the whole system actually works.

**You will learn**

- Prompting patterns: instructions, context, examples, reasoning and structured output
- Keyword search (TF-IDF and BM25), vector search and embeddings, and chunking documents
- RAG pipelines, grounding answers in sources with citations, and common failure modes
- Evaluating LLM systems: test sets, metrics, model-graded evaluation and regression testing

**You will build**

Project 13: a RAG engine over a sample robot manual, with keyword, vector and hybrid search, plus an evaluation harness that scores retrieval quality. The search lab lets you query and compare rankings.

::: career
"AI engineer" roles that build LLM-powered products grew fast in recent years. RAG and evaluation are their bread and butter.
:::

**Read later:** *AI Engineering* by Chip Huyen (O'Reilly, 2025); Anthropic's prompt engineering documentation; *Introduction to Information Retrieval* by Manning, Raghavan and Schütze (free online).

## m14

An agent is an LLM in a loop: it reads the situation, decides on an action, calls a tool, looks at the result and repeats until the job is done. Agents can drive software and, increasingly, robots. This module shows how to build one that is useful, and how to keep it reliable and safe.

**You will learn**

- The agent loop and how it relates to the robot's sense, think, act loop
- Tools, function calling, JSON schemas and argument validation
- Planning, memory, error recovery and multi-step tasks
- Guardrails, permissions, human approval, step limits, evaluation, and connecting a real LLM API once you are online

**You will build**

Project 14: an agent framework that drives the simulated robot through tools such as `move_to`, `pick` and `place`. It runs offline with a built-in rule-based model and has an optional adapter for a real LLM API. You will also write evaluations that score it across a suite of tasks. The agent lab lets you step through a trace.

::: career
Agentic systems are among the most in-demand skills in AI engineering, and safety-minded agent design is especially valued in robotics.
:::

**Read later:** Anthropic's article *Building effective agents* (2024); the ReAct paper (Yao et al., 2022); the documentation for tool use in any major LLM API.

## m15

What if nobody can write down the right behaviour, but you can say what is good and bad? Reinforcement learning lets an agent discover behaviour by trial and error, guided by reward. It has taught robots to walk, balance and grasp, and it is used to fine-tune language models.

**You will learn**

- Markov decision processes: states, actions, rewards, discounting and policies
- Value iteration and policy iteration when you have a model
- Q-learning, exploration versus exploitation, and learning without a model
- Policy gradients (REINFORCE), actor-critic ideas, reward hacking and sim-to-real transfer

**You will build**

Project 15: Q-learning in a gridworld, then a policy-gradient agent that learns to balance a pole on a cart in a physics simulation you write. The Q-learning lab shows values and a policy appearing from experience.

::: career
RL engineers work on locomotion, manipulation and LLM fine-tuning. RL basics also help you read robotics research papers.
:::

**Read later:** *Reinforcement Learning: An Introduction* by Sutton and Barto (2nd edition, free online); David Silver's RL lectures; OpenAI's *Spinning Up in Deep RL*.

## m16

The newest robots learn from demonstrations and from internet-scale data. Vision-language-action models take in camera images and an instruction and output motor commands directly. Language models plan tasks and write robot code. This module explains these ideas, how they connect to everything you have built, and how real robot software is organised with ROS 2.

**You will learn**

- Behaviour cloning, compounding errors, DAgger, and modern policies such as action chunking and diffusion policies
- Vision-language-action models, cross-robot datasets and world models
- LLMs as task planners, code-writing robot controllers, grounding and safety layers
- ROS 2 concepts (nodes, topics, services, actions, transforms), simulators, and how to start with real hardware on a budget

**You will build**

Project 16: a robot that learns to follow walls from demonstrations, improved with DAgger, running on a mini-ROS message bus you write, so ROS 2 will feel familiar the first time you use it.

::: career
Robot learning and foundation models are where much of the industry's investment is going. Being fluent in both classical robotics and robot learning is a rare and valuable combination.
:::

**Read later:** the RT-2, Open X-Embodiment, Diffusion Policy and OpenVLA papers; the official ROS 2 documentation and tutorials; the MuJoCo and Gazebo documentation.

## cap

Time to put the brain together. Your Warehouse Rover takes a typed command such as "bring the red tote to dock A, then charge", turns it into jobs, orders them and checks its battery, plans paths with A*, keeps track of where it is with an EKF that fuses wheel odometry, a gyro and landmark sightings, follows its paths with pure pursuit, and stops, waits and replans when a person or a pallet gets in the way. When a command makes no sense, it asks instead of guessing. Then you evaluate it properly on a suite of scenarios, measure what each part is worth, and present it the way a professional would.

**You will learn**

- System design: requirements, components, interfaces and failure handling
- Integration: making independently built parts work together, layer by layer
- Evaluation: scenarios, metrics, ablations, logging and honest reporting
- Presenting engineering work: a README, a demo and a write-up

**You will build**

Project 17, the *Warehouse Rover*: ten tasks that connect the whole course, scored on eight scenarios, with stretch goals when you want more. You finish with a portfolio piece you can show employers. The rover lab runs a version of the whole system in your browser.

::: career
An end-to-end, evaluated system with honest metrics is the strongest portfolio item a junior candidate can have.
:::

**Read later:** the documentation of a real navigation framework (the ROS 2 Nav2 project) to compare your design with an industrial one.

## car

Skills become a career when other people can see them. This unit maps the jobs in AI and robotics, shows you how to turn the course projects into a portfolio and résumé, prepares you for interviews with a bank of questions and model answers, and lays out your next 90 days, including the tools you will want once you are back online.

**You will learn**

- The main roles in robotics and AI engineering, what they do, and which skills each needs
- How to present projects: READMEs, demos, honest résumé bullets and a GitHub profile
- How technical interviews in this field work, with about sixty practice questions and answers
- A 90-day plan: ROS 2, C++, PyTorch, simulation, hardware and community

::: career
Read the first lesson of this unit early, around week 4, so you know where you are heading, then come back to the rest near the end.
:::

**Read later:** job descriptions from robotics companies you admire (collect ten and compare their skill lists with this course); the ROS Discourse forum; local robotics meetups and competitions.
