/* Lab "rover" (Capstone, Lesson 2): the whole Warehouse Rover in the browser. Type a command; the rover parses it,
   orders the jobs, plans paths with A* on an inflated map, localises with an EKF (odometry + gyro + landmarks),
   follows the path with pure pursuit, and stops, waits and replans for people and pallets you drop in its way.
   A port of the reference solution of Project 17, with the same map, constants and rules. */
(function () {
'use strict';
var K = window.LABS._kit;
var RES = 0.1, W = 120, H = 80, PRES = 0.2, PW = 60, PH = 40, INFL = 2, DT = 0.1, WB = 0.3, VMAX = 0.5;
var LOOK = 0.4, TURN_IN_PLACE = 0.5, MAXW = 1.5, STOP = 0.4, SLOW = 0.7, CONE = 30 * Math.PI / 180, REPLAN = 3.0;
var REACH = 0.4, PER_M = 0.8, IDLE = 0.02, RESERVE = 20;
var PLACES = {'charger': [2.2, 0.7], 'dock A': [0.8, 1.6], 'dock B': [0.8, 6.4], 'shelf A1': [4.05, 2.2], 'shelf A2': [4.05, 6.0],
  'shelf B1': [5.65, 2.2], 'shelf B2': [5.65, 6.0], 'shelf C1': [7.25, 2.2], 'shelf C2': [7.25, 6.0], 'shelf D1': [8.85, 2.2],
  'shelf D2': [8.85, 6.0], 'packing': [11.0, 2.0]};
var ITEMS0 = {'red tote': 'shelf A1', 'blue bin': 'shelf B2', 'spare motor': 'shelf C1', 'cable reel': 'shelf D2', 'label roll': 'packing'};
var ITEM_COL = {'red tote': 'red', 'blue bin': 'blue', 'spare motor': 'muted', 'cable reel': 'green', 'label roll': 'yellow'};
var MARKS = [[0.15, 3.0], [0.15, 6.0], [2.5, 0.15], [6.0, 0.15], [10.0, 0.15], [11.85, 3.5], [2.5, 7.85], [6.0, 7.85], [9.5, 7.85],
  [1.6, 3.55], [3.25, 1.15], [6.45, 1.15], [9.65, 1.15], [4.85, 6.85], [8.05, 6.85], [11.85, 5.5]];
var EXAMPLES = [
  ['Two deliveries', 'bring the blue bin to packing and the spare motor to dock B'],
  ['Ordered steps', 'take the cable reel to shelf A2, then go to the charger'],
  ['Deliver, then charge', 'bring the red tote to dock A, then charge'],
  ['Unknown place', 'bring the red tote to dock C']];
var FILLER = {please: 1, the: 1, an: 1, robot: 1, rover: 1, now: 1, can: 1, you: 1, could: 1};

function wrap(a) { return Math.atan2(Math.sin(a), Math.cos(a)); }
function dist(a, b) { return Math.hypot(a[0] - b[0], a[1] - b[1]); }

/* ---------------------------------------------------------------- the map (robolib.plan.warehouse_map) */
var BASE = (function () {
  var g = []; for (var r = 0; r < H; r++) g.push(new Uint8Array(W));
  function box(x0, y0, x1, y1) {
    for (var r = Math.max(0, Math.round(y0 / RES)); r < Math.min(H, Math.round(y1 / RES)); r++)
      for (var c = Math.max(0, Math.round(x0 / RES)); c < Math.min(W, Math.round(x1 / RES)); c++) g[r][c] = 1;
  }
  box(0, 0, 12, RES); box(0, 8 - RES, 12, 8); box(0, 0, RES, 8); box(12 - RES, 0, 12, 8);
  [3.0, 4.6, 6.2, 7.8, 9.4].forEach(function (x, i) { var gap = i % 2 === 0 ? 3.4 : 4.4; box(x, 1.2, x + 0.5, gap); box(x, gap + 1.0, x + 0.5, 6.8); });
  box(1.4, 3.6, 1.8, 4.0); box(10.4, 6.0, 10.5, 8); box(10.4, 6.0, 11.0, 6.1);
  return g;
})();

var _gridCache = {};
function planningGrid(extra) {
  var key = Object.keys(extra).sort().join(';');
  if (_gridCache.key === key) return _gridCache.g;
  var g = [], r, c;
  for (r = 0; r < PH; r++) { g.push(new Uint8Array(PW)); for (c = 0; c < PW; c++) g[r][c] = BASE[2 * r][2 * c] | BASE[2 * r + 1][2 * c] | BASE[2 * r][2 * c + 1] | BASE[2 * r + 1][2 * c + 1]; }
  Object.keys(extra).forEach(function (k) { var p = k.split(','), cc = +p[0], rr = +p[1]; if (rr >= 0 && rr < PH && cc >= 0 && cc < PW) g[rr][cc] = 1; });
  var out = g.map(function (row) { return Uint8Array.from(row); });
  for (r = 0; r < PH; r++) for (c = 0; c < PW; c++) if (g[r][c])
    for (var dr = -INFL; dr <= INFL; dr++) for (var dc = -INFL; dc <= INFL; dc++)
      if (dr * dr + dc * dc <= INFL * INFL && r + dr >= 0 && r + dr < PH && c + dc >= 0 && c + dc < PW) out[r + dr][c + dc] = 1;
  _gridCache = {key: key, g: out};
  return out;
}
function cellOf(x, y) { return [Math.floor(x / PRES), Math.floor(y / PRES)]; }
function centerOf(c) { return [(c[0] + 0.5) * PRES, (c[1] + 0.5) * PRES]; }
function blockedP(g, c) { return c[0] < 0 || c[1] < 0 || c[0] >= PW || c[1] >= PH || g[c[1]][c[0]] === 1; }

/* A* with octile moves and no corner cutting (robolib.plan.astar), then keep the corners (Task 2) */
function astar(g, s, t) {
  if (blockedP(g, s) || blockedP(g, t)) return null;
  var N = PW * PH, gs = new Float64Array(N).fill(Infinity), from = new Int32Array(N).fill(-1), done = new Uint8Array(N);
  var key = function (c) { return c[1] * PW + c[0]; }, hk = function (c) { var dx = Math.abs(c[0] - t[0]), dy = Math.abs(c[1] - t[1]); return Math.max(dx, dy) + (Math.SQRT2 - 1) * Math.min(dx, dy); };
  var heap = [[hk(s), 0, key(s)]]; gs[key(s)] = 0;
  function push(x) { heap.push(x); var i = heap.length - 1; while (i > 0) { var p = (i - 1) >> 1; if (heap[p][0] < x[0] || (heap[p][0] === x[0] && heap[p][1] <= x[1])) break; heap[i] = heap[p]; i = p; } heap[i] = x; }
  function pop() { var top = heap[0], last = heap.pop(); if (heap.length) { heap[0] = last; var i = 0; for (;;) { var l = 2 * i + 1, r = l + 1, m = i; if (l < heap.length && lt(heap[l], heap[m])) m = l; if (r < heap.length && lt(heap[r], heap[m])) m = r; if (m === i) break; var tmp = heap[m]; heap[m] = heap[i]; heap[i] = tmp; i = m; } } return top; }
  function lt(a, b) { return a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]); }
  var tk = key(t);
  while (heap.length) {
    var it = pop(), k = it[2];
    if (done[k]) continue;
    done[k] = 1;
    if (k === tk) { var path = []; for (var q = k; q !== -1; q = from[q]) path.push([q % PW, (q / PW) | 0]); return path.reverse(); }
    var c = k % PW, r = (k / PW) | 0;
    for (var dc = -1; dc <= 1; dc++) for (var dr = -1; dr <= 1; dr++) {
      if (!dc && !dr) continue;
      var n = [c + dc, r + dr];
      if (blockedP(g, n) || (dc && dr && (blockedP(g, [c + dc, r]) || blockedP(g, [c, r + dr])))) continue;
      var ng = gs[k] + (dc && dr ? Math.SQRT2 : 1), nk = key(n);
      if (ng < gs[nk]) { gs[nk] = ng; from[nk] = k; push([ng + hk(n), -ng, nk]); }
    }
  }
  return null;
}
function nearestFree(g, c) {
  for (var rad = 0; rad <= 4; rad++) {
    var best = null;
    for (var dc = -rad; dc <= rad; dc++) for (var dr = -rad; dr <= rad; dr++) {
      var n = [c[0] + dc, c[1] + dr];
      if (!blockedP(g, n)) { var d = dc * dc + dr * dr; if (!best || d < best[0]) best = [d, n]; }
    }
    if (best) return best[1];
  }
  return null;
}
function straighten(cells) {
  var out = cells.slice(0, 1);
  for (var i = 1; i < cells.length - 1; i++) {
    var a = out[out.length - 1], b = cells[i], c = cells[i + 1];
    if ((b[0] - a[0]) * (c[1] - b[1]) !== (b[1] - a[1]) * (c[0] - b[0])) out.push(b);
  }
  if (cells.length > 1) out.push(cells[cells.length - 1]);
  return out;
}
function planPath(g, start, goal) {
  var ends = [start, goal].map(function (p) { var c = cellOf(p[0], p[1]); return blockedP(g, c) ? nearestFree(g, c) : c; });
  if (!ends[0] || !ends[1]) return null;
  var cells = astar(g, ends[0], ends[1]);
  if (!cells) return null;
  var pts = straighten(cells).map(centerOf);
  if (pts.length < 2) pts = [pts[0], pts[0]];
  pts[0] = [start[0], start[1]]; pts[pts.length - 1] = [goal[0], goal[1]];
  return pts;
}
function pathLength(p) { var s = 0; for (var i = 0; i + 1 < p.length; i++) s += dist(p[i], p[i + 1]); return s; }

/* ---------------------------------------------------------------- understanding commands (Tasks 1 and 3) */
function lookup(name, table, kind) {
  for (var k in table) if (k.toLowerCase() === name) return k;
  throw new Error("I don't know " + kind + " called '" + name + "'. Known " + (kind === 'a place' ? 'places' : 'items') + ': ' + Object.keys(table).join(', ') + '.');
}
function parse(text) {
  var groups = [];
  text.toLowerCase().split(/\bthen\b/).forEach(function (gt) {
    var jobs = [];
    gt.split(/\band\b|,/).forEach(function (part) {
      part = part.replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(function (w) { return w && !FILLER[w]; }).join(' ');
      if (!part) return;
      var m;
      if (/^(go )?(re)?charge$/.test(part)) jobs.push({type: 'charge'});
      else if ((m = /^(?:go|drive|return|head) to (.+)$/.exec(part))) jobs.push({type: 'goto', place: lookup(m[1], PLACES, 'a place')});
      else if ((m = /^(?:(?:bring|take|move|deliver|carry|fetch) )?(.+?)(?: from (.+?))? to (.+)$/.exec(part)))
        jobs.push({type: 'deliver', item: lookup(m[1], ITEMS0, 'an item'), from: m[2] ? lookup(m[2], PLACES, 'a place') : null, to: lookup(m[3], PLACES, 'a place')});
      else throw new Error("Sorry, I did not understand '" + part + "'. Try: bring the red tote to dock A.");
    });
    if (jobs.length) groups.push(jobs);
  });
  return groups;
}
function permutations(a) {
  if (a.length <= 1) return [a.slice()];
  var out = [];
  a.forEach(function (x, i) { permutations(a.slice(0, i).concat(a.slice(i + 1))).forEach(function (p) { out.push([x].concat(p)); }); });
  return out;
}
function planMission(groups, start, items, battery, g) {
  var cache = {};
  function d(a, b) { if (a === b) return 0; var k = a + '|' + b; if (!(k in cache)) { var p = planPath(g, PLACES[a], PLACES[b]); cache[k] = p ? pathLength(p) : 1e6; } return cache[k]; }
  function legsOf(job) {
    if (job.type === 'deliver') return [{to: job.from || items[job.item], action: 'pick', item: job.item}, {to: job.to, action: 'place', item: job.item}];
    if (job.type === 'goto') return [{to: job.place, action: null, item: null}];
    return [{to: 'charger', action: 'charge', item: null}];
  }
  function len(legs, here) { var s = 0; legs.forEach(function (l) { s += d(here, l.to); here = l.to; }); return s; }
  var legs = [], here = start;
  groups.forEach(function (gr) {
    var best = null;
    permutations(gr).forEach(function (order) {
      var cand = []; order.forEach(function (j) { cand = cand.concat(legsOf(j)); });
      var L = len(cand, here); if (!best || L < best[0] - 1e-9) best = [L, cand];
    });
    legs = legs.concat(best[1]); here = legs[legs.length - 1].to;
  });
  var total = len(legs, start);
  if (battery - PER_M * total < RESERVE) legs.unshift({to: 'charger', action: 'charge', item: null});
  return {legs: legs, length: total};
}

/* ---------------------------------------------------------------- the lab */
window.LABS.rover = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Warehouse Rover', 'Interactive lab');
  var inp = K.el('input', 'labtext');
  inp.type = 'text'; inp.value = EXAMPLES[0][1]; inp.spellcheck = false;
  inp.setAttribute('aria-label', 'Command for the rover');
  root.appendChild(inp);
  var cnv = K.canvas(root, {ratio: 0.68, min: 240, max: 520, label: 'The warehouse from above: shelves, places, landmarks, the rover, its planned path, its lidar and its pose estimate'});
  var ctx = cnv.ctx, col = K.colors(), v = null;
  var S = {speed: 4, loc: 'ekf', wheels: 'normal'};
  var ctl = K.controls(root);
  var row0 = K.row(ctl);
  EXAMPLES.forEach(function (e) { K.button(row0, e[0], function () { inp.value = e[1]; go(); }); });
  K.select(ctl, 'Localisation', [['ekf', 'EKF: odometry + gyro + landmarks'], ['dead', 'Odometry + gyro only']], S.loc, function (x) { S.loc = x; });
  K.select(ctl, 'Wheels', [['normal', 'Slightly off (1.2% and 0.5%)'], ['worn', 'Worn (3% and 1.5%)']], S.wheels, function (x) { S.wheels = x; setWheels(); });
  K.select(ctl, 'Speed', [['1', 'Real time'], ['4', '4× faster'], ['12', '12× faster']], String(S.speed), function (x) { S.speed = +x; });
  var row = K.row(ctl);
  K.button(row, 'Go', function () { go(); }, '');
  var bPause = K.button(row, 'Pause', function () { if (loop.isRunning()) { loop.stop(); bPause.textContent = 'Resume'; } else if (st.mission) { loop.start(); bPause.textContent = 'Pause'; } draw(); });
  K.button(row, 'Person steps in', function () { dropObstacle(0.5, 0.3, 12); });
  K.button(row, 'Drop a pallet', function () { dropObstacle(0.8, 0.3, 1e9); });
  K.button(row, 'Reset', function () { reset(); });
  var read = K.readout(root);
  var logEl = K.el('div', 'agtlog'); logEl.setAttribute('aria-live', 'polite'); root.appendChild(logEl);

  var st, rng = K.rng(7), scale = [1.012, 0.995], bias = 0.004;
  function setWheels() { if (S.wheels === 'worn') { scale = [1.03, 0.985]; bias = 0.01; } else { scale = [1.012, 0.995]; bias = 0.004; } }
  function reset() {
    loop.stop(); bPause.textContent = 'Pause';
    rng = K.rng(7);
    st = {truth: [2.2, 0.7, 0], x: [2.2, 0.7, 0], P: [[0.01, 0, 0], [0, 0.01, 0], [0, 0, 0.003]], time: 0, battery: 100, items: Object.assign({}, ITEMS0),
      carrying: null, obstacles: [], world: BASE.map(function (r) { return Uint8Array.from(r); }), blocked: {}, mission: null, path: null, trace: [[2.2, 0.7]],
      scan: [], seen: [], collisions: 0, touching: false, replans: 0, lines: [], status: 'go', dist: 0};
    say('hint', 'Type a command or pick an example, then press Go. Drop a person or a pallet in front of the rover while it drives.');
    draw();
  }
  function say(cls, text, tag) { st.lines.push([cls, text, tag || (st.time ? K.fmt(st.time, 1) + ' s' : 'rover')]); if (st.lines.length > 80) st.lines.shift(); renderLog(); }
  function renderLog() {
    logEl.innerHTML = st.lines.map(function (l) { return '<div class="al ' + l[0] + '"><span class="tag">' + K.esc(l[2]) + '</span>' + K.esc(l[1]) + '</div>'; }).join('');
    logEl.scrollTop = logEl.scrollHeight;
  }

  /* the true world: obstacles drawn into the 0.1 m grid while they are active */
  function refreshWorld() {
    st.world = BASE.map(function (r) { return Uint8Array.from(r); });
    st.obstacles.forEach(function (o) {
      if (st.time < o[4] || st.time >= o[5]) return;
      for (var r = Math.floor(o[1] / RES); r < Math.ceil(o[3] / RES); r++) for (var c = Math.floor(o[0] / RES); c < Math.ceil(o[2] / RES); c++)
        if (r >= 0 && r < H && c >= 0 && c < W) st.world[r][c] = 1;
    });
  }
  function occ(c, r) { return c < 0 || r < 0 || c >= W || r >= H || st.world[r][c] === 1; }
  function ray(x, y, a, max) {
    var c = Math.floor(x / RES), r = Math.floor(y / RES);
    if (occ(c, r)) return 0;
    var dx = Math.cos(a), dy = Math.sin(a), sc = dx > 0 ? 1 : -1, sr = dy > 0 ? 1 : -1;
    var tc = dx ? ((c + (sc > 0)) * RES - x) / dx : Infinity, tr = dy ? ((r + (sr > 0)) * RES - y) / dy : Infinity;
    var dtc = dx ? Math.abs(RES / dx) : Infinity, dtr = dy ? Math.abs(RES / dy) : Infinity, t;
    for (;;) {
      if (tc < tr) { t = tc; tc += dtc; c += sc; } else { t = tr; tr += dtr; r += sr; }
      if (t >= max) return max;
      if (occ(c, r)) return t;
    }
  }
  function dropObstacle(w, h, secs) {
    if (!st.mission) { say('hint', 'Start a mission first: obstacles appear 1.2 m in front of the moving rover.'); return; }
    var p = st.truth, cx = p[0] + 1.2 * Math.cos(p[2]), cy = p[1] + 1.2 * Math.sin(p[2]);
    var across = Math.abs(Math.cos(p[2])) > Math.abs(Math.sin(p[2]));   /* w is across the robot's path, h along it */
    var hx = across ? h / 2 : w / 2, hy = across ? w / 2 : h / 2;
    var o = [cx - hx, cy - hy, cx + hx, cy + hy, st.time, st.time + secs];
    var gap = function (q) { return Math.hypot(Math.max(o[0] - q[0], 0, q[0] - o[2]), Math.max(o[1] - q[1], 0, q[1] - o[3])); };
    if (gap(p) < 0.5 || (st.goal && gap(st.goal) < 0.5)) { say('hint', 'Not here: that would land on the rover or on the place it is driving to. Try again in a moment.', 'world'); return; }
    st.obstacles.push(o);
    refreshWorld();
    say('blocked', secs > 1e8 ? 'A pallet is put down in the rover\'s way. It stays.' : 'A person steps in front of the rover for ' + secs + ' s.', 'world');
  }

  /* ---- the brain */
  function go() {
    reset();
    var cmd = inp.value.trim();
    say('task', cmd, 'command');
    var groups;
    try { groups = parse(cmd); } catch (e) { say('answer', e.message, 'question'); say('hint', 'The rover asks instead of guessing, and does not move.'); return; }
    var plan = planMission(groups, 'charger', st.items, st.battery, planningGrid({}));
    say('say', 'Jobs: ' + groups.map(function (g) { return g.map(function (j) { return j.type === 'deliver' ? j.item + ' → ' + j.to : j.type === 'goto' ? 'go to ' + j.place : 'charge'; }).join(' and '); }).join(', then ') + '.', 'parsed');
    say('say', 'Plan: ' + plan.legs.map(function (l) { return l.to + (l.action ? ' (' + l.action + ')' : ''); }).join(' → ') + '. About ' + K.fmt(plan.length, 1) + ' m, ' +
      K.fmt(PER_M * plan.length, 0) + '% of the battery.', 'plan');
    st.mission = {legs: plan.legs, i: -1};
    nextLeg();
    loop.start();
  }
  function nextLeg() {
    var m = st.mission;
    m.i++;
    if (m.i >= m.legs.length) { finish(true, 'Mission complete.'); return; }
    var leg = m.legs[m.i];
    st.goal = PLACES[leg.to];
    st.path = planPath(planningGrid(st.blocked), [st.x[0], st.x[1]], st.goal);
    st.idx = 0; st.blockedTime = 0; st.legStart = st.time;
    if (!st.path) { finish(false, 'No path to ' + leg.to + '.'); return; }
    say('call', 'Leg ' + (m.i + 1) + ' of ' + m.legs.length + ': drive to ' + leg.to + ' (' + K.fmt(pathLength(st.path), 1) + ' m).', 'plan');
  }
  function finish(ok, msg) {
    say(ok ? 'answer' : 'err', msg + ' Time ' + K.fmt(st.time, 0) + ' s, driven ' + K.fmt(st.dist, 1) + ' m, battery ' + K.fmt(st.battery, 0) + '%, ' +
      st.collisions + ' collision' + (st.collisions === 1 ? '' : 's') + ', final pose error ' + K.fmt(100 * dist(st.x, st.truth), 1) + ' cm.', ok ? 'done' : 'failed');
    st.mission = null; st.path = null; loop.stop();
  }
  function act(leg) {
    var near = function (p) { return dist(st.truth, PLACES[p]) <= REACH; }, ok = true, msg;
    if (leg.action === 'pick') {
      if (st.carrying) { ok = false; msg = 'already carrying the ' + st.carrying; }
      else if (!near(st.items[leg.item])) { ok = false; msg = 'the ' + leg.item + ' is out of reach'; }
      else { st.items[leg.item] = 'robot'; st.carrying = leg.item; msg = 'picked up the ' + leg.item + ' at ' + leg.to; }
    } else if (leg.action === 'place') {
      var here = Object.keys(PLACES).filter(near)[0];
      if (st.carrying !== leg.item || !here) { ok = false; msg = 'cannot put down the ' + leg.item; }
      else { st.items[leg.item] = here; st.carrying = null; msg = 'put down the ' + leg.item + ' at ' + here; }
    } else if (leg.action === 'charge') {
      if (!near('charger')) { ok = false; msg = 'not at the charger'; }
      else { msg = 'charged from ' + K.fmt(st.battery, 0) + '% to 100%'; st.time += (100 - st.battery) / 5; st.battery = 100; }
    } else msg = 'arrived at ' + leg.to;
    say(ok ? 'say' : 'err', msg, 'action');
    if (ok) nextLeg(); else finish(false, 'Mission stopped: ' + msg + '.');
  }
  function step() {
    var m = st.mission, leg = m.legs[m.i];
    /* sense */
    st.scan = [];
    for (var b = 0; b < 15; b++) { var a = -Math.PI / 2 + Math.PI * b / 14; st.scan.push([a, Math.min(4, ray(st.truth[0], st.truth[1], st.truth[2] + a, 4) + rng.gauss(0, 1) * 0.02)]); }
    /* safety (Task 7) */
    var front = Infinity;
    st.scan.forEach(function (s) { if (Math.abs(s[0]) <= CONE + 1e-9) front = Math.min(front, s[1]); });
    var status = front < STOP ? 'stop' : front < SLOW ? 'slow' : 'go';
    if (status === 'stop' && st.status !== 'stop' && !(st.time - (st.lastStopLog || -9) < 3)) { say('blocked', 'Something ' + K.fmt(front, 2) + ' m ahead: stop.', 'safety'); st.lastStopLog = st.time; }
    st.status = status;
    st.blockedTime = status === 'stop' ? st.blockedTime + DT : 0;
    if (st.blockedTime > REPLAN) {
      var added = [];
      st.scan.forEach(function (s) {
        if (s[1] < 1.5) [s[1], s[1] + 0.2].forEach(function (d) { var k = cellOf(st.x[0] + d * Math.cos(st.x[2] + s[0]), st.x[1] + d * Math.sin(st.x[2] + s[0])).join(','); if (!st.blocked[k]) { st.blocked[k] = 1; added.push(k); } });
      });
      var p = planPath(planningGrid(st.blocked), [st.x[0], st.x[1]], st.goal);
      if (p) { st.path = p; st.idx = 0; st.replans++; say('blocked', 'Blocked for 3 s: marked it on the map and planned a way round (' + K.fmt(pathLength(p), 1) + ' m).', 'replan'); }
      else { added.forEach(function (k) { delete st.blocked[k]; }); say('blocked', 'Blocked, and no way round: waiting.', 'replan'); }
      st.blockedTime = 0;
    }
    /* control (Task 6) */
    var x = st.x, last = st.path[st.path.length - 1], toGoal = dist(x, last);
    if (toGoal < 0.12) { act(leg); return; }
    var target = last, i;
    for (i = st.idx; i < st.path.length - 1; i++) {
      var A = st.path[i], B = st.path[i + 1], dx = B[0] - A[0], dy = B[1] - A[1], fx = A[0] - x[0], fy = A[1] - x[1];
      var qa = dx * dx + dy * dy; if (!qa) continue;
      var qb = 2 * (fx * dx + fy * dy), qc = fx * fx + fy * fy - LOOK * LOOK, disc = qb * qb - 4 * qa * qc;
      if (disc < 0) continue;
      var s = (-qb + Math.sqrt(disc)) / (2 * qa);
      if (s >= 0 && s <= 1) { target = [A[0] + s * dx, A[1] + s * dy]; break; }
    }
    st.idx = Math.min(i, st.path.length - 2);
    var err = wrap(Math.atan2(target[1] - x[1], target[0] - x[0]) - x[2]), vv, w;
    if (Math.abs(err) > TURN_IN_PLACE) { vv = 0; w = Math.max(-MAXW, Math.min(MAXW, 2 * err)); }
    else {
      vv = Math.min(status === 'slow' ? VMAX / 2 : VMAX, 0.6 * toGoal + 0.1) * Math.max(0.3, Math.cos(err));
      var xr = Math.cos(x[2]) * (target[0] - x[0]) + Math.sin(x[2]) * (target[1] - x[1]), yr = -Math.sin(x[2]) * (target[0] - x[0]) + Math.cos(x[2]) * (target[1] - x[1]);
      w = Math.max(-MAXW, Math.min(MAXW, vv * 2 * yr / Math.max(1e-9, xr * xr + yr * yr)));
    }
    var vl = vv - w * WB / 2, vr = vv + w * WB / 2;
    if (status === 'stop') { var mid = (vl + vr) / 2; vl -= mid; vr -= mid; }
    /* the true robot moves (real wheel sizes, a little slip) */
    var dl = vl * DT * scale[0] * (1 + rng.gauss(0, 1) * 0.01), dr = vr * DT * scale[1] * (1 + rng.gauss(0, 1) * 0.01);
    var d = (dl + dr) / 2, dth = (dr - dl) / WB, T = st.truth, mth = T[2] + dth / 2;
    st.truth = [T[0] + d * Math.cos(mth), T[1] + d * Math.sin(mth), T[2] + dth];
    st.dist += Math.abs(d); st.time += DT;
    st.battery = Math.max(0, st.battery - PER_M * Math.abs(d) - IDLE * DT);
    if (st.trace.length < 6000) st.trace.push([st.truth[0], st.truth[1]]);
    refreshWorld();
    var clear = 1; for (var k2 = 0; k2 < 16; k2++) clear = Math.min(clear, ray(st.truth[0], st.truth[1], 2 * Math.PI * k2 / 16, 1));
    var touching = clear < 0.2;
    if (touching && !st.touching) { st.collisions++; say('err', 'COLLISION at (' + K.fmt(st.truth[0], 2) + ', ' + K.fmt(st.truth[1], 2) + ').', 'world'); }
    st.touching = touching;
    /* estimate (Tasks 4 and 5): encoders give the distance, the gyro the turn */
    var dEnc = (vl + vr) / 2 * DT, gyro = dth / DT + bias + rng.gauss(0, 1) * 0.01, dtheta = gyro * DT;
    ekfPredict(dEnc, dtheta, Math.pow(0.03 * dEnc, 2) + 1e-6, Math.pow(0.02 * DT, 2) + Math.pow(0.05 * dtheta, 2));
    st.seen = [];
    if (S.loc === 'ekf') MARKS.forEach(function (L) {
      var ddx = L[0] - st.truth[0], ddy = L[1] - st.truth[1], rr = Math.hypot(ddx, ddy), ang = Math.atan2(ddy, ddx), bear = wrap(ang - st.truth[2]);
      if (rr > 4 || rr < 0.3 || Math.abs(bear) > 80 * Math.PI / 180 || ray(st.truth[0], st.truth[1], ang, rr) < rr - 0.2) return;
      if (ekfUpdate(L, rr + rng.gauss(0, 1) * 0.03, bear + rng.gauss(0, 1) * 0.02)) st.seen.push(L);
    });
    if (st.time - st.legStart > 150) finish(false, 'Leg timed out.');
  }
  function mm(A, B) { return A.map(function (r) { return B[0].map(function (_, j) { return r.reduce(function (s, a, k) { return s + a * B[k][j]; }, 0); }); }); }
  function tr(A) { return A[0].map(function (_, j) { return A.map(function (r) { return r[j]; }); }); }
  function add(A, B) { return A.map(function (r, i) { return r.map(function (a, j) { return a + B[i][j]; }); }); }
  function ekfPredict(d, dth, qd, qt) {
    var th = st.x[2] + dth / 2, c = Math.cos(th), s = Math.sin(th);
    st.x = [st.x[0] + d * c, st.x[1] + d * s, wrap(st.x[2] + dth)];
    var F = [[1, 0, -d * s], [0, 1, d * c], [0, 0, 1]], V = [[c, -0.5 * d * s], [s, 0.5 * d * c], [0, 1]];
    st.P = add(mm(mm(F, st.P), tr(F)), mm(mm(V, [[qd, 0], [0, qt]]), tr(V)));
  }
  function ekfUpdate(L, rng_, bear) {
    var x = st.x, dx = L[0] - x[0], dy = L[1] - x[1], q = dx * dx + dy * dy, r = Math.sqrt(q);
    var vin = [rng_ - r, wrap(bear - wrap(Math.atan2(dy, dx) - x[2]))], Hm = [[-dx / r, -dy / r, 0], [dy / q, -dx / q, -1]];
    var S2 = add(mm(mm(Hm, st.P), tr(Hm)), [[0.0025, 0], [0, 0.0009]]), det = S2[0][0] * S2[1][1] - S2[0][1] * S2[1][0];
    var Si = [[S2[1][1] / det, -S2[0][1] / det], [-S2[1][0] / det, S2[0][0] / det]];
    var d2 = vin[0] * (Si[0][0] * vin[0] + Si[0][1] * vin[1]) + vin[1] * (Si[1][0] * vin[0] + Si[1][1] * vin[1]);
    if (d2 > 9.21) return false;
    var Kg = mm(mm(st.P, tr(Hm)), Si);
    st.x = [x[0] + Kg[0][0] * vin[0] + Kg[0][1] * vin[1], x[1] + Kg[1][0] * vin[0] + Kg[1][1] * vin[1], wrap(x[2] + Kg[2][0] * vin[0] + Kg[2][1] * vin[1])];
    var KH = mm(Kg, Hm);
    st.P = mm([[1 - KH[0][0], -KH[0][1], -KH[0][2]], [-KH[1][0], 1 - KH[1][1], -KH[1][2]], [-KH[2][0], -KH[2][1], 1 - KH[2][2]]], st.P);
    return true;
  }

  /* ---- drawing */
  function draw() {
    if (!v) return;
    var s = v.s, ink = K.rgb(col.ink).join(',');
    ctx.clearRect(0, 0, cnv.W, cnv.H);
    ctx.fillStyle = col.bg2; ctx.fillRect(v.X(0), v.Y(8), 12 * s, 8 * s);
    var grid = planningGrid(st.blocked);                       /* the inflated map the planner sees */
    ctx.fillStyle = 'rgba(' + ink + ',0.07)';
    for (var r = 0; r < PH; r++) for (var c = 0; c < PW; c++) if (grid[r][c]) ctx.fillRect(v.X(c * PRES), v.Y((r + 1) * PRES), PRES * s + 0.5, PRES * s + 0.5);
    ctx.fillStyle = 'rgba(' + K.rgb(col.orange).join(',') + ',0.25)';
    Object.keys(st.blocked).forEach(function (k) { var p = k.split(','); ctx.fillRect(v.X(p[0] * PRES), v.Y((+p[1] + 1) * PRES), PRES * s, PRES * s); });
    ctx.fillStyle = col.ink;
    for (r = 0; r < H; r++) for (c = 0; c < W; c++) if (BASE[r][c]) ctx.fillRect(v.X(c * RES), v.Y((r + 1) * RES), RES * s + 0.5, RES * s + 0.5);
    st.obstacles.forEach(function (o) {
      var on = st.time >= o[4] && st.time < o[5];
      ctx.fillStyle = on ? col.red : 'rgba(' + K.rgb(col.red).join(',') + ',0.18)';
      ctx.fillRect(v.X(o[0]), v.Y(o[3]), (o[2] - o[0]) * s, (o[3] - o[1]) * s);
    });
    var fs = Math.max(9, Math.min(12, s * 0.17));
    Object.keys(PLACES).forEach(function (n) {
      var p = PLACES[n];
      K.dot(ctx, v.X(p[0]), v.Y(p[1]), Math.max(2.5, s * 0.05), 'transparent', col.muted);
      var left = n.indexOf('shelf') === 0, lx = v.X(p[0]) + (left ? -5 : 5), ly = v.Y(p[1]) - 7;
      ctx.font = fs + 'px ' + (K.css('--body') || 'system-ui, sans-serif');
      var tw = ctx.measureText(n).width;
      ctx.fillStyle = 'rgba(' + K.rgb(col.bg).join(',') + ',0.85)';
      ctx.fillRect(left ? lx - tw - 2 : lx - 2, ly - fs * 0.6, tw + 4, fs * 1.2);
      K.label(ctx, n, lx, ly, col.muted, {size: fs, align: left ? 'right' : 'left'});
    });
    MARKS.forEach(function (L) {
      ctx.fillStyle = col.blue; var m = Math.max(3, s * 0.07);
      ctx.fillRect(v.X(L[0]) - m / 2, v.Y(L[1]) - m / 2, m, m);
    });
    var stack = {};
    Object.keys(st.items).forEach(function (it) {
      var at = st.items[it]; if (at === 'robot') return;
      var p = PLACES[at], n = stack[at] = (stack[at] || 0) + 1, m = Math.max(5, s * 0.12);
      ctx.fillStyle = col[ITEM_COL[it]]; ctx.fillRect(v.X(p[0]) - m / 2 + (n - 1) * (m + 2) - 2 * m, v.Y(p[1]) + 4, m, m);
    });
    if (st.trace.length > 1) {
      ctx.strokeStyle = 'rgba(' + K.rgb(col.orange).join(',') + ',0.55)'; ctx.lineWidth = 1.5; ctx.beginPath();
      st.trace.forEach(function (p, j) { if (j) ctx.lineTo(v.X(p[0]), v.Y(p[1])); else ctx.moveTo(v.X(p[0]), v.Y(p[1])); });
      ctx.stroke();
    }
    if (st.path) {
      ctx.strokeStyle = col.muted; ctx.lineWidth = 1.5; ctx.setLineDash([5, 4]); ctx.beginPath();
      st.path.forEach(function (p, j) { if (j) ctx.lineTo(v.X(p[0]), v.Y(p[1])); else ctx.moveTo(v.X(p[0]), v.Y(p[1])); });
      ctx.stroke(); ctx.setLineDash([]);
    }
    var T = st.truth;
    if (st.mission) {
      ctx.strokeStyle = 'rgba(' + K.rgb(col.green).join(',') + ',0.35)'; ctx.lineWidth = 1;
      ctx.beginPath();
      st.scan.forEach(function (b) { ctx.moveTo(v.X(T[0]), v.Y(T[1])); ctx.lineTo(v.X(T[0] + b[1] * Math.cos(T[2] + b[0])), v.Y(T[1] + b[1] * Math.sin(T[2] + b[0]))); });
      ctx.stroke();
      ctx.strokeStyle = col.blue; ctx.setLineDash([2, 3]); ctx.beginPath();
      st.seen.forEach(function (L) { ctx.moveTo(v.X(T[0]), v.Y(T[1])); ctx.lineTo(v.X(L[0]), v.Y(L[1])); });
      ctx.stroke(); ctx.setLineDash([]);
    }
    /* the estimate (hollow) and the truth (filled) */
    var R = 0.2 * s;
    ctx.strokeStyle = col.ink; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(v.X(st.x[0]), v.Y(st.x[1]), R, 0, 2 * Math.PI); ctx.stroke();
    ctx.fillStyle = col.orange; ctx.beginPath(); ctx.arc(v.X(T[0]), v.Y(T[1]), R, 0, 2 * Math.PI); ctx.fill();
    K.arrow(ctx, v.X(T[0]), v.Y(T[1]), v.X(T[0] + 0.3 * Math.cos(T[2])), v.Y(T[1] + 0.3 * Math.sin(T[2])), col.ink, 2, 6);
    if (st.carrying) { var mm2 = Math.max(5, s * 0.12); ctx.fillStyle = col[ITEM_COL[st.carrying]]; ctx.fillRect(v.X(T[0]) - mm2 / 2, v.Y(T[1]) - mm2 / 2, mm2, mm2); }
    var leg = st.mission && st.mission.legs[st.mission.i];
    read.innerHTML = '<span><b>time</b> ' + K.fmt(st.time, 1) + ' s</span><span><b>battery</b> ' + K.fmt(st.battery, 0) + '%</span>' +
      '<span><b>leg</b> ' + (leg ? leg.to + (leg.action ? ' (' + leg.action + ')' : '') : '—') + '</span>' +
      '<span><b>safety</b> ' + (st.mission ? st.status : '—') + '</span>' +
      '<span><b>pose error</b> ' + K.fmt(100 * dist(st.x, st.truth), 1) + ' cm</span>' +
      '<span><b>replans</b> ' + st.replans + '</span><span' + (st.collisions ? ' class="bad"' : '') + '><b>collisions</b> ' + st.collisions + '</span>' +
      '<span style="flex-basis:100%"><small>Filled circle: where the rover really is. Hollow circle: where it thinks it is. Blue squares: landmarks (dotted lines when seen). Grey: the inflated map it plans on.</small></span>';
  }

  var loop = K.loop(root, function (dt) {
    if (!st.mission) { loop.stop(); draw(); return; }
    st.acc = (st.acc || 0) + Math.min(dt, 0.1) * S.speed;
    var n = 0;
    while (st.acc >= DT && st.mission && n < 40) { step(); st.acc -= DT; n++; }
    draw();
  });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { v = K.view(cnv.W, cnv.H, 0, 12, 0, 8, 6); draw(); };
  reset();
  cnv.onresize();
  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); }};
}};
})();
