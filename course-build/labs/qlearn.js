/* Lab "qlearn" (Module 15, Lesson 3): tabular Q-learning (or SARSA) on the warehouse floor of Project 15.
   The robot starts at S and must reach the charger G without rolling off the loading-dock edge X.
   Cells are shaded by max Q (green good, red bad) and show the greedy action; the chart shows returns. */
(function () {
'use strict';
var K = window.LABS._kit;

var LAYOUT = ['...#...', '.......', '.......', 'SXXXXXG'];
var ROWS = LAYOUT.length, COLS = LAYOUT[0].length, N = ROWS * COLS, START = 21;
var MOVES = [[-1, 0], [0, 1], [1, 0], [0, -1]];
function cell(s) { return LAYOUT[Math.floor(s / COLS)].charAt(s % COLS); }
function terminal(s) { var c = cell(s); return c === 'G' || c === 'X'; }
function move(s, a) {
  var r = Math.floor(s / COLS) + MOVES[a][0], c = s % COLS + MOVES[a][1];
  if (r < 0 || c < 0 || r >= ROWS || c >= COLS || LAYOUT[r].charAt(c) === '#') return s;
  return r * COLS + c;
}
function argmax(q) { var b = 0; for (var i = 1; i < 4; i++) if (q[i] > q[b]) b = i; return b; }
function untried(q) { return q[0] === 0 && q[1] === 0 && q[2] === 0 && q[3] === 0; }

window.LABS.qlearn = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Q-learning gridworld', 'Interactive lab');
  var grid = K.canvas(root, {ratio: 0.6, min: 200, max: 360, label: 'Warehouse floor: learned values and greedy actions'});
  var chart = K.canvas(root, {ratio: 0.26, min: 120, max: 170, label: 'Return per episode during training'});
  var ctl = K.controls(root);
  var P = {slip: 0.1, eps: 0.2, alpha: 0.5, gamma: 0.95, algo: 'q', speed: 'fast'};
  K.slider(ctl, {label: 'Slip probability', min: 0, max: 0.4, step: 0.05, value: P.slip, fmt: function (x) { return K.fmt(x, 2); }}, function (x) { P.slip = x; });
  K.slider(ctl, {label: 'Exploration ε', min: 0, max: 1, step: 0.05, value: P.eps, fmt: function (x) { return K.fmt(x, 2); }}, function (x) { P.eps = x; });
  K.slider(ctl, {label: 'Learning rate α', min: 0.05, max: 1, step: 0.05, value: P.alpha, fmt: function (x) { return K.fmt(x, 2); }}, function (x) { P.alpha = x; });
  K.slider(ctl, {label: 'Discount γ', min: 0.5, max: 0.99, step: 0.01, value: P.gamma, fmt: function (x) { return K.fmt(x, 2); }}, function (x) { P.gamma = x; });
  K.select(ctl, 'Method', [['q', 'Q-learning (off-policy)'], ['sarsa', 'SARSA (on-policy)']], 'q', function (x) { P.algo = x; });
  K.select(ctl, 'Run speed', [['slow', 'Slow: watch each move'], ['fast', 'Fast: 2 episodes per frame'], ['turbo', 'Turbo: 40 episodes per frame']], 'fast', function (x) { P.speed = x; });
  var row = K.row(ctl);
  var runBtn = K.button(row, 'Run', function () { if (loop.isRunning()) stop(); else { loop.start(); runBtn.textContent = 'Pause'; } }, '');
  K.button(row, 'Step', function () { stop(); stepOnce(); draw(); });
  K.button(row, 'Episode', function () { stop(); finishEpisode(); draw(); });
  K.button(row, 'Reset', function () { stop(); reset(); });
  var read = K.readout(root);
  var col = K.colors(), S;

  function reset() {
    S = {Q: [], rng: K.rng(7), s: START, a: null, ret: 0, t: 0, trail: [START], returns: [], fell: [], steps: 0, test: null};
    for (var i = 0; i < N; i++) S.Q.push([0, 0, 0, 0]);
    draw();
  }
  function choose(s) {
    if (S.rng.next() < P.eps) return Math.floor(S.rng.next() * 4);
    var q = S.Q[s];
    if (untried(q)) return Math.floor(S.rng.next() * 4);   // break ties at random for unvisited cells
    return argmax(q);
  }
  function envStep(s, a, rng) {
    if (P.slip > 0 && rng.next() < P.slip) a = (a + (rng.next() < 0.5 ? 1 : 3)) % 4;
    var s2 = move(s, a), c = cell(s2);
    if (c === 'G') return [s2, 10, true];
    if (c === 'X') return [s2, -10, true];
    return [s2, -0.1, false];
  }
  function stepOnce() {
    if (S.a === null) S.a = choose(S.s);
    var s = S.s, a = S.a, out = envStep(s, a, S.rng), s2 = out[0], r = out[1], done = out[2];
    var a2 = done ? null : choose(s2), nxt = 0;
    if (!done) nxt = P.algo === 'q' ? Math.max.apply(null, S.Q[s2]) : S.Q[s2][a2];
    S.Q[s][a] += P.alpha * (r + (done ? 0 : P.gamma * nxt) - S.Q[s][a]);
    S.ret += r; S.t++; S.steps++; S.s = s2; S.a = a2; S.trail.push(s2);
    S.test = null;
    if (done || S.t >= 100) {
      S.returns.push(S.ret); S.fell.push(r === -10 ? 1 : 0);
      S.last = {ret: S.ret, fell: r === -10, goal: r === 10, t: S.t};
      S.s = START; S.a = null; S.ret = 0; S.t = 0; S.trail = [START];
      return true;
    }
    return false;
  }
  function finishEpisode() { var n = 0; while (!stepOnce() && n++ < 200) { /* keep going */ } }
  function greedyTest() {
    var rng = K.rng(99), wins = 0, falls = 0, steps = 0, n = 200;
    for (var e = 0; e < n; e++) {
      var s = START, t, out = null;
      for (t = 0; t < 100; t++) { out = envStep(s, argmax(S.Q[s]), rng); s = out[0]; if (out[2]) break; }
      if (out && out[1] === 10) wins++;
      if (out && out[1] === -10) falls++;
      steps += Math.min(t + 1, 100);
    }
    return {win: wins / n, fell: falls / n, steps: steps / n};
  }
  var slowAcc = 0;
  var loop = K.loop(root, function (dt) {
    if (P.speed === 'slow') {
      slowAcc += dt;
      if (slowAcc < 0.09) return;
      slowAcc = 0;
      stepOnce();
    } else {
      var n = P.speed === 'turbo' ? 40 : 2;
      for (var i = 0; i < n; i++) finishEpisode();
    }
    draw();
  });
  function stop() { loop.stop(); runBtn.textContent = 'Run'; if (S) readout(); }

  function draw() { drawGrid(); drawChart(); readout(); }
  function drawGrid() {
    var ctx = grid.ctx, W = grid.W, H = grid.H;
    ctx.clearRect(0, 0, W, H);
    var v = K.view(W, H, 0, COLS, 0, ROWS, 8), cs = v.s;
    var green = K.rgb(col.green), red = K.rgb(col.red);
    for (var s = 0; s < N; s++) {
      var r = Math.floor(s / COLS), c = s % COLS, x = v.X(c), y = v.Y(ROWS - r), ch = cell(s);
      if (ch === '#') { ctx.fillStyle = col.muted; ctx.globalAlpha = 0.8; ctx.fillRect(x, y, cs, cs); ctx.globalAlpha = 1; continue; }
      if (ch === 'X' || ch === 'G') {
        ctx.fillStyle = 'rgba(' + (ch === 'X' ? red : green).join(',') + ',0.55)'; ctx.fillRect(x, y, cs, cs);
        K.label(ctx, ch === 'X' ? 'edge' : 'G', x + cs / 2, y + cs / 2, col.ink, {size: Math.min(14, cs * 0.28), align: 'center', bold: true});
        continue;
      }
      var q = S.Q[s], V = Math.max.apply(null, q), k = Math.min(1, Math.abs(V) / 10);
      ctx.fillStyle = 'rgba(' + (V >= 0 ? green : red).join(',') + ',' + (0.08 + 0.5 * k).toFixed(3) + ')';
      ctx.fillRect(x, y, cs, cs);
      if (!untried(q)) {
        var a = argmax(q), dx = MOVES[a][1], dy = MOVES[a][0], cx = x + cs / 2, cy = y + cs / 2 + cs * 0.06;
        K.arrow(ctx, cx - dx * cs * 0.2, cy - dy * cs * 0.2, cx + dx * cs * 0.22, cy + dy * cs * 0.22, col.ink, Math.max(1.5, cs * 0.04), Math.max(6, cs * 0.16));
      }
      if (cs >= 34) K.label(ctx, K.fmt(V, 1), x + 4, y + 9, col.muted, {size: cs >= 50 ? 11 : 9});
    }
    ctx.strokeStyle = col.line; ctx.lineWidth = 1;
    for (var i = 0; i <= COLS; i++) { ctx.beginPath(); ctx.moveTo(Math.round(v.X(i)) + 0.5, v.Y(0)); ctx.lineTo(Math.round(v.X(i)) + 0.5, v.Y(ROWS)); ctx.stroke(); }
    for (var j = 0; j <= ROWS; j++) { ctx.beginPath(); ctx.moveTo(v.X(0), Math.round(v.Y(j)) + 0.5); ctx.lineTo(v.X(COLS), Math.round(v.Y(j)) + 0.5); ctx.stroke(); }
    var sx = v.X(START % COLS), sy = v.Y(ROWS - Math.floor(START / COLS));
    ctx.strokeStyle = col.blue; ctx.lineWidth = 2; ctx.strokeRect(sx + 2, sy + 2, cs - 4, cs - 4);
    if (S.trail.length > 1) {
      ctx.strokeStyle = col.orange; ctx.lineWidth = 2.5; ctx.lineJoin = 'round'; ctx.globalAlpha = 0.8; ctx.beginPath();
      S.trail.forEach(function (p, n) {
        var px = v.X(p % COLS) + cs / 2, py = v.Y(ROWS - Math.floor(p / COLS)) + cs / 2;
        if (n) ctx.lineTo(px, py); else ctx.moveTo(px, py);
      });
      ctx.stroke(); ctx.globalAlpha = 1;
    }
    K.dot(ctx, v.X(S.s % COLS) + cs / 2, v.Y(ROWS - Math.floor(S.s / COLS)) + cs / 2, Math.max(5, cs * 0.14), col.orange, col.ink);
  }
  function drawChart() {
    var ctx = chart.ctx, W = chart.W, H = chart.H, R = S.returns, n = R.length;
    ctx.clearRect(0, 0, W, H);
    var L = 34, B = 18, T = 8, Rt = 8, pw = W - L - Rt, ph = H - T - B;
    var ymin = -12, ymax = 10, xmax = Math.max(50, n);
    function X(i) { return L + pw * i / xmax; }
    function Y(y) { return T + ph * (ymax - y) / (ymax - ymin); }
    ctx.strokeStyle = col.line; ctx.lineWidth = 1;
    [-10, 0, 10].forEach(function (y) { ctx.beginPath(); ctx.moveTo(L, Math.round(Y(y)) + 0.5); ctx.lineTo(W - Rt, Math.round(Y(y)) + 0.5); ctx.stroke(); K.label(ctx, String(y), L - 5, Y(y), col.muted, {size: 10, align: 'right'}); });
    K.label(ctx, 'return (orange: average of 25)', L + 4, Y(10) + 10, col.muted, {size: 10});
    K.label(ctx, n ? 'episode ' + n : 'no episodes yet', W - Rt, H - 7, col.muted, {size: 10, align: 'right'});
    if (!n) return;
    var stride = Math.max(1, Math.floor(n / 600));
    ctx.fillStyle = col.muted; ctx.globalAlpha = 0.35;
    for (var i = 0; i < n; i += stride) ctx.fillRect(X(i + 0.5) - 1, Y(Math.max(ymin, R[i])) - 1, 2, 2);
    ctx.globalAlpha = 1;
    ctx.strokeStyle = col.orange; ctx.lineWidth = 2; ctx.beginPath();
    var w = 25, sum = 0;
    for (var k = 0; k < n; k++) {
      sum += R[k]; if (k >= w) sum -= R[k - w];
      var m = sum / Math.min(k + 1, w);
      if (k % stride && k !== n - 1) continue;
      if (k) ctx.lineTo(X(k + 0.5), Y(Math.max(ymin, m))); else ctx.moveTo(X(k + 0.5), Y(Math.max(ymin, m)));
    }
    ctx.stroke();
  }
  function readout() {
    var n = S.returns.length, last = S.returns.slice(-50), fl = S.fell.slice(-50);
    var mean = last.length ? last.reduce(function (a, b) { return a + b; }, 0) / last.length : 0;
    var falls = fl.reduce(function (a, b) { return a + b; }, 0);
    if (!loop.isRunning() && n && !S.test) S.test = greedyTest();
    var html = '<span><b>episodes</b> ' + n + '</span><span><b>steps of experience</b> ' + S.steps + '</span>';
    if (n) html += '<span><b>last 50</b> mean return ' + K.fmt(mean, 2) + ', fell ' + falls + '</span>';
    if (S.test) html += '<span><b>greedy test (200 runs, no exploring)</b> reached G ' + Math.round(100 * S.test.win) + '%, ' +
      '<span class="' + (S.test.fell > 0.15 ? 'bad' : '') + '">fell ' + Math.round(100 * S.test.fell) + '%</span>, ' + K.fmt(S.test.steps, 1) + ' steps</span>';
    else if (!n) html += '<span>Press <b>Run</b> to start learning, or <b>Step</b> to watch single moves.</span>';
    read.innerHTML = html;
  }
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  grid.onresize = function () { if (S) draw(); };
  chart.onresize = function () { if (S) draw(); };
  reset();
  return {destroy: function () { loop.destroy(); grid.destroy(); chart.destroy(); unTheme(); }};
}};
})();
