"""A small knowledge base for Modules 13 and 14: the operator manual of a fictional warehouse rover,
the RB-7, plus labelled questions for evaluating search and question answering.

    MANUAL               list of {"id", "title", "text"} sections
    QUESTIONS            list of {"q", "sections", "answer"}: the sections that answer it and key words
                         that a correct answer must contain; sections == [] means the manual has no answer
    manual_text()        the whole manual as one string, with "## title" headings
    OfflineReader        a stand-in for a language model that answers ONLY from sources in its prompt

Everything about the RB-7 is invented for this course.
"""
import math
import re

MANUAL = [
    {"id": "overview", "title": "RB-7 overview",
     "text": "The RB-7 is an autonomous warehouse rover that moves boxes, crates and bins between shelves and "
             "loading docks. It drives on two powered wheels with a rear caster and carries loads on a lifting "
             "deck. It navigates with a 2-D lidar, wheel odometry and a forward camera, and receives jobs from the "
             "fleet server over Wi-Fi. One RB-7 can complete about 40 transport jobs per hour in a typical aisle layout."},
    {"id": "specs", "title": "Technical specifications",
     "text": "The rover weighs 68 kg without a load. The maximum payload is 120 kg, evenly spread on the deck. "
             "The deck lifts loads up to 15 cm in 4 seconds. Top speed is 1.5 m/s in open areas. The footprint is "
             "80 cm by 60 cm and the turning radius is zero, because the rover can turn on the spot. "
             "Operating temperature is 0 to 40 degrees Celsius."},
    {"id": "battery", "title": "Battery",
     "text": "The RB-7 uses a 48 V lithium iron phosphate battery with a capacity of 40 Ah. A full charge gives "
             "about 8 hours of typical work. The rover returns to its charger automatically when the charge falls "
             "below 20 percent. Never store a battery below 10 percent charge for more than a week, because deep "
             "discharge damages the cells. The battery lasts about 3,000 full charge cycles."},
    {"id": "charging", "title": "Charging",
     "text": "Charging from 20 to 100 percent takes 90 minutes on the standard dock charger. The fast charger "
             "reaches 80 percent in 40 minutes but should be used at most twice per day to protect the battery. "
             "The status light pulses green while charging and stays solid green when the battery is full. "
             "Do not charge the battery below 5 degrees Celsius."},
    {"id": "speed", "title": "Speed limits",
     "text": "Speed is limited to 1.5 m/s in open areas, 0.8 m/s in aisles and 0.3 m/s within 2 metres of a "
             "person. When the rover carries more than 80 kg, all speed limits are reduced by one third. "
             "Speed limits are enforced by the safety controller and cannot be raised by fleet software."},
    {"id": "safety_zones", "title": "Safety fields",
     "text": "A certified safety lidar watches two fields around the rover. If an obstacle enters the warning "
             "field, about 1.5 metres ahead at full speed, the rover slows down. If an obstacle enters the "
             "protective field, about 0.5 metres ahead, the rover stops within 0.3 seconds. The fields grow with "
             "speed. The safety lidar works independently of the navigation software."},
    {"id": "estop", "title": "Emergency stop",
     "text": "Each RB-7 has two red emergency stop buttons, one on each side. Pressing either button cuts power "
             "to the wheel motors and the lift immediately. To restart, twist the button to release it, check the "
             "area, then press the blue reset button for 2 seconds. Every emergency stop is logged with a time "
             "stamp and sent to the fleet server."},
    {"id": "people", "title": "Working near people",
     "text": "Staff must wear a high-visibility vest in rover areas. Never stand on the deck or ride the rover. "
             "Do not walk directly in front of a moving rover; it will stop, but repeated stops slow the whole "
             "fleet. When you need to work in an aisle, use the fleet app to block the aisle first."},
    {"id": "lift", "title": "Lifting deck",
     "text": "The lifting deck raises a load by up to 15 cm so the rover can carry shelving units and pallets on "
             "legs. Loads must be centred within 10 cm of the middle of the deck. The deck will refuse to lift if "
             "its load sensors measure more than 120 kg or an off-centre load. Keep hands and feet away from the "
             "deck edges while it moves."},
    {"id": "navigation", "title": "Navigation and maps",
     "text": "The RB-7 localizes on a stored occupancy map with a particle filter that fuses lidar scans and "
             "wheel odometry. Routes are planned on the map with A* and followed with pure pursuit. If the map "
             "changes a lot, for example after shelves are moved, an operator must record a new map with the "
             "mapping tool. Localization confidence below 60 percent makes the rover stop and ask for help."},
    {"id": "docking", "title": "Docking at stations",
     "text": "Charging docks and loading docks carry reflective markers. The rover aligns with a dock using its "
             "camera and the markers, and docks with a final accuracy of 1 cm. Keep at least 1 metre clear in "
             "front of every dock. A blocked dock is reported to the fleet server after 30 seconds."},
    {"id": "fleet", "title": "Fleet server and jobs",
     "text": "The fleet server assigns jobs, manages traffic at crossings and keeps rovers out of blocked aisles. "
             "A job has a pickup location, a drop-off location and a priority from 1 (urgent) to 5. If a rover "
             "loses Wi-Fi for more than 10 seconds it finishes its current move, stops at the next safe spot and "
             "waits for the connection to return."},
    {"id": "lights", "title": "Status lights",
     "text": "Solid blue means idle and ready. Moving blue means driving a job. Pulsing green means charging and "
             "solid green means fully charged. A yellow light means the rover needs attention, for example a blocked "
             "path or low localization confidence. Flashing red means a fault or an emergency stop."},
    {"id": "errors_a", "title": "Error codes E01 to E06",
     "text": "E01: emergency stop pressed. Release the button and press reset. E02: protective field blocked "
             "for more than 60 seconds. Clear the path. E03: localization lost. Push the rover to a known marker "
             "or reload the map. E04: battery temperature too high. Let the rover cool for 30 minutes in a "
             "shaded area. E05: wheel motor overcurrent, often caused by debris in a wheel. Switch off and clean "
             "the wheels. E06: lift overload. Remove part of the load."},
    {"id": "errors_b", "title": "Error codes E07 to E12",
     "text": "E07: lidar window dirty. Clean it with a soft dry cloth. E08: camera blocked or dirty. E09: Wi-Fi "
             "lost for more than 2 minutes. E10: charger contact fault. Clean the charging contacts on the rover "
             "and the dock. E11: software watchdog reset; report it if it happens more than once a day. E12: "
             "safety controller fault. Do not use the rover; call service."},
    {"id": "maintenance", "title": "Maintenance schedule",
     "text": "Daily: wipe the lidar window and the camera, and check the emergency stop buttons. Weekly: clean "
             "the wheels and the caster, and check the charging contacts. Every 3 months: replace the wheel "
             "treads if worn below 3 mm and test the safety fields with the test target. Every year: a "
             "certified technician inspects the safety system and the battery."},
    {"id": "wheels", "title": "Wheels and treads",
     "text": "The drive wheels have replaceable polyurethane treads, 20 mm thick when new. Replace treads when "
             "they wear below 3 mm, or if they are cut or flat-spotted. Worn treads make odometry less accurate "
             "and lengthen stopping distance. Always replace both treads together."},
    {"id": "cleaning", "title": "Cleaning",
     "text": "Switch the rover off before cleaning. Use a damp cloth on the body and a soft dry cloth on the "
             "lidar window and camera lens. Never use a pressure washer or solvents. The rover has an IP rating of IP54: "
             "protected against dust and splashing water, but not against jets of water."},
    {"id": "storage", "title": "Storage and transport",
     "text": "To store the rover for more than a month, charge the battery to between 50 and 60 percent and "
             "switch it off with the main switch. Store it between 5 and 25 degrees Celsius. Recharge stored "
             "rovers to 50 percent every 3 months. Lift the rover only at the four marked lifting points."},
    {"id": "updates", "title": "Software updates",
     "text": "Software updates are installed by the fleet server overnight while the rover is charging. An update "
             "takes about 15 minutes and never starts below 50 percent charge. After an update, the rover runs a "
             "self-test before accepting jobs. The safety controller firmware can only be updated by service staff."},
    {"id": "loads", "title": "Allowed loads",
     "text": "The RB-7 may carry boxes, crates, bins and shelving units up to 120 kg. Loads must not hang more "
             "than 10 cm over the edge of the deck and must not be taller than 1.8 metres. Liquids must be in "
             "closed containers. Hazardous goods may only be carried if the site safety officer approves it."},
    {"id": "wifi", "title": "Network requirements",
     "text": "The rover needs Wi-Fi coverage of at least -70 dBm in every area where it drives. It uses the 5 GHz "
             "band and roams between access points. Each rover needs about 2 Mbit/s for normal operation and "
             "up to 20 Mbit/s while sending camera images for remote help."},
    {"id": "remote_help", "title": "Remote help",
     "text": "When the rover is stuck it can ask a remote operator for help. The operator sees the camera image "
             "and the map and can approve a new route or drive the rover slowly by joystick at up to 0.3 m/s. "
             "Remote driving always keeps the safety fields active."},
    {"id": "commissioning", "title": "Commissioning a new site",
     "text": "Commissioning takes about two days per 10,000 square metres. Steps: survey the Wi-Fi, record the "
             "map, place the dock markers, define aisles and speed zones in the fleet app, test the safety "
             "fields, and run 50 test jobs without an operator stepping in before going live."},
]

# Each question lists the section ids that contain the answer, and words a correct answer must contain.
QUESTIONS = [
    {"q": "What is the maximum payload of the RB-7?", "sections": ["specs", "loads"], "answer": ["120"]},
    {"q": "How many hours of work does a full charge give?", "sections": ["battery"], "answer": ["8 hours"]},
    {"q": "Below what charge does the rover return to its charger automatically?", "sections": ["battery"], "answer": ["20"]},
    {"q": "How long does charging from 20 to 100 percent take?", "sections": ["charging"], "answer": ["90 minutes"]},
    {"q": "How often per day may the fast charger be used?", "sections": ["charging"], "answer": ["twice"]},
    {"q": "What is the speed limit in aisles?", "sections": ["speed"], "answer": ["0.8"]},
    {"q": "What is the speed limit near a person?", "sections": ["speed", "remote_help"], "answer": ["0.3"]},
    {"q": "What happens to speed limits when the load is above 80 kg?", "sections": ["speed"], "answer": ["one third"]},
    {"q": "How quickly does the rover stop when something enters the protective field?", "sections": ["safety_zones"], "answer": ["0.3 seconds"]},
    {"q": "How do I restart after pressing an emergency stop button?", "sections": ["estop", "errors_a"], "answer": ["reset"]},
    {"q": "What does error E05 mean?", "sections": ["errors_a"], "answer": ["overcurrent"]},
    {"q": "What should I do about error E04?", "sections": ["errors_a"], "answer": ["cool"]},
    {"q": "What does E10 mean and how do I fix it?", "sections": ["errors_b"], "answer": ["charging contacts"]},
    {"q": "Which error means the safety controller has a fault?", "sections": ["errors_b"], "answer": ["E12"]},
    {"q": "What does a flashing red status light mean?", "sections": ["lights"], "answer": ["fault"]},
    {"q": "What does a yellow light mean?", "sections": ["lights"], "answer": ["attention"]},
    {"q": "When should the wheel treads be replaced?", "sections": ["wheels", "maintenance"], "answer": ["3 mm"]},
    {"q": "What kind of cloth should be used on the lidar window?", "sections": ["cleaning", "errors_b"], "answer": ["dry cloth"]},
    {"q": "Can I use a pressure washer on the rover?", "sections": ["cleaning"], "answer": ["never"]},
    {"q": "What charge should the battery have when the rover is stored for more than a month?", "sections": ["storage"], "answer": ["50"]},
    {"q": "How high does the lifting deck raise a load?", "sections": ["lift", "specs"], "answer": ["15 cm"]},
    {"q": "How far off centre may a load be?", "sections": ["lift"], "answer": ["10 cm"]},
    {"q": "What happens if the rover loses Wi-Fi for more than 10 seconds?", "sections": ["fleet"], "answer": ["stops"]},
    {"q": "What localization confidence makes the rover stop and ask for help?", "sections": ["navigation"], "answer": ["60"]},
    {"q": "How much space must be kept clear in front of a dock?", "sections": ["docking"], "answer": ["1 metre"]},
    {"q": "When are software updates installed?", "sections": ["updates"], "answer": ["overnight"]},
    {"q": "What Wi-Fi coverage does the rover need?", "sections": ["wifi"], "answer": ["-70"]},
    {"q": "How many test jobs are needed before a new site goes live?", "sections": ["commissioning"], "answer": ["50"]},
    {"q": "How much does the rover weigh without a load?", "sections": ["specs"], "answer": ["68 kg"]},
    {"q": "What is the IP rating of the rover?", "sections": ["cleaning"], "answer": ["IP54"]},
    # how real users type: typos and other word forms
    {"q": "what is the maximun payload", "sections": ["specs", "loads"], "answer": ["120"], "kind": "typo"},
    {"q": "speed limt in aisels?", "sections": ["speed"], "answer": ["0.8"], "kind": "typo"},
    {"q": "how do i clean the lidr windw", "sections": ["cleaning", "errors_b"], "answer": ["dry cloth"], "kind": "typo"},
    {"q": "batery temprature too high, what now?", "sections": ["errors_a"], "answer": ["cool"], "kind": "typo"},
    {"q": "how long is recharging from 20 to 100 percent", "sections": ["charging"], "answer": ["90 minutes"], "kind": "typo"},
    {"q": "when shuold the wheel treds be replaced", "sections": ["wheels", "maintenance"], "answer": ["3 mm"], "kind": "typo"},
    {"q": "how do i restrat after presing the emergancy stop button", "sections": ["estop", "errors_a"], "answer": ["reset"], "kind": "typo"},
    # questions the manual cannot answer: a good system says it does not know
    {"q": "What is the price of an RB-7?", "sections": [], "answer": []},
    {"q": "Can the RB-7 climb stairs?", "sections": [], "answer": []},
    {"q": "Which company manufactures the lidar?", "sections": [], "answer": []},
    {"q": "Does the rover work outdoors in the rain?", "sections": [], "answer": []},
    {"q": "How many rovers can one fleet server control?", "sections": [], "answer": []},
]

IDK = "I don't know: the sources do not say."


def manual_text():
    return "\n\n".join("## %s\n%s" % (s["title"], s["text"]) for s in MANUAL)


_STOP = set("a an the of to in on for and or is are be by at it its this that with as from what which how "
            "do does i my can when should much many long far what's who whom will would there their about "
            "per than more any mean means happen happens need needed fix must may kept get tell rover itself "
            "error code should could i'm you your after before now just".split())


def _stem(w):
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("oes"):
        return w[:-2]
    for suf in ("ing", "ers", "er", "ed", "es", "s"):
        if suf == "s" and w.endswith(("ss", "us", "is")):
            break
        if len(w) >= len(suf) + 2 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    if len(w) > 4 and w.endswith("e"):
        w = w[:-1]
    return w


def _words(text):
    return [_stem(w) for w in re.findall(r"[a-z0-9][a-z0-9\-.]*[a-z0-9]|[a-z0-9]", text.lower()) if w not in _STOP]


def _edit_distance(a, b):
    """Levenshtein distance, with a swap of two neighbouring letters counting as one edit."""
    prev2, prev = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        prev2, prev = prev, cur
    return prev[-1]


def _closest(w, vocab):
    """w itself if it is in vocab, else the closest vocab word within 1 edit (2 for words of 6+ letters)."""
    if w in vocab:
        return w
    if any(ch.isdigit() for ch in w):              # never guess codes or numbers
        return None
    limit = 2 if len(w) >= 6 else 1
    best, best_d = None, limit + 1
    for v in sorted(vocab):
        if abs(len(v) - len(w)) <= limit:
            d = _edit_distance(w, v)
            if d < best_d:
                best, best_d = v, d
    return best


def _is_stop_typo(w):
    return len(w) >= 4 and any(abs(len(w) - len(s)) <= 1 and _edit_distance(w, s) <= 1 for s in _STOP if len(s) >= 4)


class OfflineReader:
    """A stand-in for a language model in a retrieval-augmented system.

    reader(prompt) -> reply. The prompt must contain numbered sources, one per line, in the form
        [1] some text ...
    and a line starting "Question:". The reader splits the sources into sentences and scores each by the
    question words it contains, with rare words counting more than common ones (an IDF weight over the
    sentences in the prompt). It answers with the best sentence (plus the next one if it is very short)
    and its source number, as in "The maximum payload is 120 kg, evenly spread on the deck. [2]".
    If no sentence covers at least `min_overlap` of the question's weighted words, it replies with IDK.

    It never uses knowledge outside the prompt, which makes it a strict, predictable test of retrieval.
    A real LLM is more fluent, and less predictable: it may also answer from memory, rightly or wrongly.
    """

    def __init__(self, min_overlap=0.4):
        self.min_overlap = min_overlap
        self.calls = 0

    def __call__(self, prompt):
        self.calls += 1
        q = ""
        sources = []
        for line in prompt.splitlines():
            m = re.match(r"\s*\[(\d+)\]\s*(.*)", line)
            if m:
                sources.append((int(m.group(1)), m.group(2)))
            elif line.strip().lower().startswith("question:"):
                q = line.split(":", 1)[1]
        qw = {w for w in _words(q) if not _is_stop_typo(w)}
        if not qw or not sources:
            return IDK
        sents = []
        for num, text in sources:
            parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]
            for k, sent in enumerate(parts):
                nxt = parts[k + 1] if k + 1 < len(parts) else ""
                sents.append((num, sent, nxt, set(_words(sent))))
        n = len(sents)
        vocab = set().union(*(x[3] for x in sents))
        match = {w: _closest(w, vocab) for w in qw}          # tolerate typos: closest word in the sources
        weight = {w: math.log(1 + n / (1 + sum(match[w] in x[3] for x in sents))) if match[w] else math.log(1 + n)
                  for w in qw}
        total = sum(weight.values())
        best, best_score, best_src = None, 0.0, None
        for num, sent, nxt, sw in sents:
            score = sum(weight[w] for w in qw if match[w] and match[w] in sw) / total
            if score > best_score:
                best = sent if len(sent.split()) >= 10 or not nxt else sent + " " + nxt
                best_score, best_src = score, num
        if best is None or best_score < self.min_overlap:
            return IDK
        return "%s [%d]" % (best, best_src)
