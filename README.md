# Build a Robot Brain

**AI and robotics from scratch. Offline, hands-on, deep.**

A complete course that takes you from your first line of Python to a warehouse robot that
understands commands, plans routes, knows where it is, avoids people and explains what it did.
Everything is built from scratch in plain Python, so you understand every piece.

**Open the course: <https://carb0ned0.github.io/robotic-brain/>**

- 66 lessons in 18 units, planned as 6 to 7 hours a week for 18 weeks
- 19 interactive labs, a quiz in every lesson, spaced-repetition flashcards, notes and search
- 17 projects with tests and reference solutions, ending in a capstone that is portfolio-ready
- Python built in: run every lesson example, write and test the projects, and use a playground,
  all in the browser and all offline
- Cheat sheets, a 450-term glossary, a career unit with a 64-question interview bank
- A phone-sized PDF edition and a download for laptops

## Install the app

The site is an installable app (a PWA). Once installed, it works with no internet connection,
Python included. Your progress, notes and project code stay on your device.

| Device | How to install |
|---|---|
| **Android** (Chrome) | Open the site and tap **Install the app** on the home page, or open Chrome's menu (⋮) and choose **Install app** / **Add to Home screen**. |
| **iPhone and iPad** (Safari) | Open the site in Safari, tap **Share**, then **Add to Home Screen**. Open it once from the home screen while online. |
| **Windows, macOS, Linux** (Chrome or Edge) | Open the site and click the install icon at the right of the address bar, or find **Install** in the browser menu (Chrome puts it under *Cast, save and share*). In Safari on macOS: **File → Add to Dock**. |

After installing, open the app once while online and wait until **Settings** says
*Python is saved for offline use* (about 13 MB, downloaded once). From then on it needs no
connection. Under **Progress and backup** you can download a full backup of your progress and
code, and restore it on another device.

## Other ways to use it

- **PDF for phones**: [course.pdf](https://carb0ned0.github.io/robotic-brain/course.pdf) has
  every lesson, quiz (answers at the end of each lesson) and flashcard on phone-sized pages.
- **Download for a laptop**:
  [build-a-robot-brain.zip](https://carb0ned0.github.io/robotic-brain/build-a-robot-brain.zip)
  holds `course.html` (the whole course in one file), the PDF and the `projects` folder. Unzip it
  and read `START-HERE.txt`. The projects run on any Python 3.9 or newer, with no packages to
  install:

  ```
  cd projects
  python3 check.py p01            # test your code (Windows: py check.py p01)
  python3 p01_python_toolkit/demo.py
  ```

## What you will learn

| Part | Units |
|---|---|
| 1. Toolkit | Python from zero · Math for robots and AI |
| 2. Robotics core | How robots work · Robot arms · Control · Uncertainty and estimation · Localization and mapping · Planning |
| 3. Machine learning from scratch | Learning from data · Neural networks · Robot vision |
| 4. Building with AI | Language models from scratch · Using LLMs well · Agents and tool use |
| 5. Embodied AI | Reinforcement learning · Robot foundation models and the real-world stack · Capstone: Warehouse Rover |
| 6. Career | Your AI-robotics career |

Projects: robot toolkit · maths library · diff-drive simulator and odometry · an arm that draws ·
PID and pure pursuit · Kalman sensor fusion · localization and mapping · navigation stack ·
machine learning on robot data · autograd and an MLP · robot vision · a tiny GPT · a RAG engine ·
a robot agent · learning to balance · behaviour cloning on a mini-ROS · **the Warehouse Rover**.

## Repository layout

```
course/                 what learners download
  projects/             17 projects, the shared robolib library and check.py
  course.pdf            the PDF edition (built locally with tools/pdf.js)
  START-HERE.txt
course-build/           everything that builds the course
  content/              lessons in Markdown, syllabus, glossary, cheat sheets
  labs/                 the interactive labs (plain JavaScript on canvas)
  shell/                the app: HTML template, styles, editor, Python worker, service worker
  projects-src/         master project files (solutions marked up for starter generation)
  tools/                checks and renderers (verify, apptest, shots, pdf, screens, icons)
  vendor/               Pyodide, CodeMirror bundle and fonts, with their licences
.github/workflows/      builds, tests and deploys the site to GitHub Pages on every push to main
```

## Building it yourself

You need Python 3.9+, [pandoc](https://pandoc.org/) and, for the browser checks, Node.js with
Playwright.

```
python3 course-build/build.py --check           # build, and run every lesson example against its printed output
python3 course/projects/check.py --all --solution
node course-build/tools/verify.js               # the single-file course: labs, quizzes, search, offline
node course-build/tools/apptest.js --all-projects   # the app: install, offline, Python, project workspaces
node course-build/tools/shots.js && node course-build/tools/pdf.js   # lab pictures, then the PDF
```

The build writes `course-build/out/course.html` (single file) and `course-build/out/site/` (the
installable app). The workflow in `.github/workflows/pages.yml` runs the project tests and the
lesson checks, then publishes the site.
