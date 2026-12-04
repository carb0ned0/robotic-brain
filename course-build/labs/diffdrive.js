/* Lab "diffdrive" (Module 3, Lesson 3): a differential-drive robot, its wheel encoders and odometry.
   The true robot moves with slip and a wheel-size error; odometry only sees encoder ticks. */
(function () {
'use strict';
var K = window.LABS._kit;
var B = 0.3, RW = 0.05, TPR = 360, MPT = 2 * Math.PI * RW / TPR;   /* wheel base, wheel radius, encoder ticks */
var RR = 0.17, H = 1 / 120;                                         /* robot radius (m), simulation step (s) */
var AR = [-3, 3, -2, 2];                                            /* arena walls: xmin, xmax, ymin, ymax */
var TURN = (Math.PI / 2) * (B / 2) / 0.75;                          /* wheel speed for a 90° spin in 0.75 s */
var W8 = 2 * Math.PI / 12.5, D8 = W8 * B / 2;                       /* figure eight: one circle per 12.5 s */
function square(n) { return n % 540 < 450 ? [0.4, 0.4] : [-TURN, TURN]; }  /* 1.5 m at 0.4 m/s, then turn left */
function eight(n) { return n % 3000 < 1500 ? [0.4 - D8, 0.4 + D8] : [0.4 + D8, 0.4 - D8]; }
var PRESETS = {
  square: {name: 'Square (as in the lesson)', start: [-0.75, -0.75, 0], program: square},
  circle: {name: 'Circle', start: [0, -0.6, 0], vl: 0.3, vr: 0.5},
  eight: {name: 'Figure eight', start: [0, 0, 0], program: eight},
  straight: {name: 'Straight into a wall', start: [-2.6, -1.2, 0.25], vl: 0.4, vr: 0.4},
  spin: {name: 'Spin on the spot', start: [0, 0, 0], vl: -0.3, vr: 0.3},
  pivot: {name: 'Pivot on the left wheel', start: [0, 0, 0], vl: 0, vr: 0.4}
};
function wrap(a) { return a - 2 * Math.PI * Math.floor((a + Math.PI) / (2 * Math.PI)); }

window.LABS.diffdrive = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Differential drive', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.66, min: 240, max: 480, label: 'A differential-drive robot in an arena, showing its true path and the path its odometry estimates'});
  var ctx = cnv.ctx, col = K.colors(), v = null, rng = K.rng(7);
  var S = null, preset = 'square', prog = null, speed = 1, acc = 0, frames = 0;

  var ctl = K.controls(root);
  var opts = [['custom', 'Custom (use the sliders)']].concat(Object.keys(PRESETS).map(function (k) { return [k, PRESETS[k].name]; }));
  var presetSel = K.select(ctl, 'Preset', opts, preset, function (val) { choose(val); });
  var mps = function (x) { return K.fmt(x, 2) + ' m/s'; };
  var svl = K.slider(ctl, {label: 'Left wheel speed', min: -0.6, max: 0.6, step: 0.01, value: 0.4, fmt: mps}, manual);
  var svr = K.slider(ctl, {label: 'Right wheel speed', min: -0.6, max: 0.6, step: 0.01, value: 0.4, fmt: mps}, manual);
  var sslip = K.slider(ctl, {label: 'Random wheel slip', min: 0, max: 0.1, step: 0.005, value: 0.02,
    fmt: function (x) { return (100 * x).toFixed(1) + '%'; }}, function () { draw(); });
  var ssize = K.slider(ctl, {label: 'Right wheel really bigger by', min: -0.03, max: 0.03, step: 0.001, value: 0,
    fmt: function (x) { return (x > 0 ? '+' : '') + (100 * x).toFixed(1) + '%'; }}, function () { draw(); });
  K.select(ctl, 'Simulation speed', [['1', '1× (real time)'], ['3', '3×'], ['10', '10×']], '1', function (val) { speed = +val; });
  var row = K.row(ctl);
  var runBtn = K.button(row, 'Pause', function () { if (loop.isRunning()) pause(); else play(); }, '');
  K.button(row, 'Reset', function () { reset(); });
  K.button(row, 'Correct odometry', function () {
    S.odo = S.truth.slice();
    S.fixes.push(S.truth.slice(0, 2));
    S.pathO.push(null, S.truth.slice(0, 2));
    draw();
  });
  var read = K.readout(root);

  function play() { loop.start(); runBtn.textContent = 'Pause'; }
  function pause() { loop.stop(); runBtn.textContent = 'Run'; draw(); }
  function choose(key) {
    preset = key; presetSel.value = key;
    var p = PRESETS[key];
    prog = p && p.program ? p.program : null;
    if (p && !p.program) { svl.set(p.vl); svr.set(p.vr); }
    reset(); play();
  }
  function manual() {
    if (preset !== 'custom') { preset = 'custom'; presetSel.value = 'custom'; prog = null; }
    draw();
  }
  function reset() {
    var p = PRESETS[preset], st = p ? p.start : (S ? S.truth.slice() : [0, 0, 0]);
    S = {truth: st.slice(), odo: st.slice(), aL: 0, aR: 0, nL: 0, nR: 0, n: 0, sL: 1, sR: 1,
      pathT: [st.slice(0, 2)], pathO: [st.slice(0, 2)], fixes: [], dist: 0, wall: 0};
    rng.reseed(7); acc = 0;
    if (prog) { var c = prog(0); svl.set(c[0]); svr.set(c[1]); }
    draw();
  }

  function step() {
    var cmd = prog ? prog(S.n) : [svl.get(), svr.get()];
    if (prog && S.n % 6 === 0) { svl.set(cmd[0]); svr.set(cmd[1]); }
    if (S.n % 12 === 0) { var sl = sslip.get(); S.sL = 1 + rng.gauss(0, sl); S.sR = 1 + rng.gauss(0, sl); }
    /* the motors turn each wheel by the angle the robot believes gives the commanded speed */
    var al = cmd[0] / RW * H, ar = cmd[1] / RW * H;
    S.aL += al; S.aR += ar;
    /* the ground distance really covered: right wheel size error and random slip */
    var dl = al * RW * S.sL, dr = ar * RW * (1 + ssize.get()) * S.sR;
    var t = S.truth, d = (dl + dr) / 2, dth = (dr - dl) / B, mid = t[2] + dth / 2;
    var nx = t[0] + d * Math.cos(mid), ny = t[1] + d * Math.sin(mid), hit = false;
    if (nx < AR[0] + RR) { nx = AR[0] + RR; hit = true; }
    if (nx > AR[1] - RR) { nx = AR[1] - RR; hit = true; }
    if (ny < AR[2] + RR) { ny = AR[2] + RR; hit = true; }
    if (ny > AR[3] - RR) { ny = AR[3] - RR; hit = true; }
    S.wall = hit ? 60 : Math.max(0, S.wall - 1);
    S.dist += Math.hypot(nx - t[0], ny - t[1]);
    S.truth = [nx, ny, t[2] + dth];
    /* encoders count whole ticks of wheel rotation; odometry integrates the tick differences */
    var nL = Math.floor(S.aL / (2 * Math.PI) * TPR), nR = Math.floor(S.aR / (2 * Math.PI) * TPR);
    var tl = nL - S.nL, tr = nR - S.nR;
    S.nL = nL; S.nR = nR;
    if (tl || tr) {
      var o = S.odo, od = (tl + tr) * MPT / 2, oth = (tr - tl) * MPT / B, om = o[2] + oth / 2;
      S.odo = [o[0] + od * Math.cos(om), o[1] + od * Math.sin(om), o[2] + oth];
    }
    S.n++;
    if (S.n % 6 === 0) {
      S.pathT.push(S.truth.slice(0, 2)); S.pathO.push(S.odo.slice(0, 2));
      if (S.pathT.length > 7000) S.pathT.splice(0, 1000);
      if (S.pathO.length > 7000) S.pathO.splice(0, 1000);
    }
  }

  function trace(pts, color, dash) {
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.setLineDash(dash); ctx.lineJoin = 'round'; ctx.beginPath();
    var pen = false;
    for (var i = 0; i < pts.length; i++) {
      if (!pts[i]) { pen = false; continue; }
      var X = v.X(pts[i][0]), Y = v.Y(pts[i][1]);
      if (pen) ctx.lineTo(X, Y); else { ctx.moveTo(X, Y); pen = true; }
    }
    ctx.stroke(); ctx.setLineDash([]);
  }
  function robot(p, ghost) {
    var X = v.X(p[0]), Y = v.Y(p[1]), r = RR * v.s, c = Math.cos(p[2]), s = Math.sin(p[2]);
    if (ghost) {
      ctx.setLineDash([4, 3]); ctx.strokeStyle = col.orange; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(X, Y, r, 0, 2 * Math.PI); ctx.stroke(); ctx.setLineDash([]);
      ctx.beginPath(); ctx.moveTo(X, Y); ctx.lineTo(X + r * c, Y - r * s); ctx.stroke();
      return;
    }
    ctx.beginPath(); ctx.arc(X, Y, r, 0, 2 * Math.PI);
    ctx.fillStyle = col.bg2; ctx.fill(); ctx.strokeStyle = col.ink; ctx.lineWidth = 2; ctx.stroke();
    ctx.lineWidth = Math.max(3, 0.04 * v.s); ctx.lineCap = 'butt';
    [-1, 1].forEach(function (side) {             /* wheels on the axle, b/2 either side of the centre */
      var wx = p[0] - side * (B / 2) * s, wy = p[1] + side * (B / 2) * c;
      ctx.beginPath();
      ctx.moveTo(v.X(wx - 0.05 * c), v.Y(wy - 0.05 * s)); ctx.lineTo(v.X(wx + 0.05 * c), v.Y(wy + 0.05 * s));
      ctx.stroke();
    });
    ctx.lineCap = 'round'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(X, Y); ctx.lineTo(X + 0.85 * r * c, Y - 0.85 * r * s); ctx.stroke();
  }

  function draw() {
    var W = cnv.W, Hh = cnv.H;
    ctx.clearRect(0, 0, W, Hh);
    var x0 = v.X(AR[0]), x1 = v.X(AR[1]), y0 = v.Y(AR[3]), y1 = v.Y(AR[2]);
    ctx.fillStyle = col.bg; ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
    K.grid(ctx, v, AR[0], AR[1], AR[2], AR[3], 0.5, col.line);
    ctx.strokeStyle = col.ink; ctx.lineWidth = 3; ctx.strokeRect(x0, y0, x1 - x0, y1 - y0);
    /* scale bar */
    var sx = v.X(AR[0] + 0.2), sy = v.Y(AR[2] + 0.18);
    ctx.strokeStyle = col.muted; ctx.lineWidth = 2; ctx.beginPath();
    ctx.moveTo(sx, sy - 4); ctx.lineTo(sx, sy); ctx.lineTo(sx + v.s, sy); ctx.lineTo(sx + v.s, sy - 4); ctx.stroke();
    K.label(ctx, '1 m', sx + v.s / 2, sy - 10, col.muted, {size: 12, align: 'center'});

    S.fixes.forEach(function (q) { K.dot(ctx, v.X(q[0]), v.Y(q[1]), 6, null, col.blue); });
    trace(S.pathT, col.ink, []);
    trace(S.pathO, col.orange, [7, 5]);
    var err = Math.hypot(S.odo[0] - S.truth[0], S.odo[1] - S.truth[1]);
    if (err > 0.03) {
      ctx.strokeStyle = col.muted; ctx.lineWidth = 1; ctx.setLineDash([2, 3]); ctx.beginPath();
      ctx.moveTo(v.X(S.truth[0]), v.Y(S.truth[1])); ctx.lineTo(v.X(S.odo[0]), v.Y(S.odo[1])); ctx.stroke(); ctx.setLineDash([]);
    }
    robot(S.odo, true);
    robot(S.truth, false);
    if (frames++ % 6 === 0 || !loop.isRunning()) readout(err);
  }

  function readout(err) {
    var f = function (x) { return K.fmt(x, 2); };
    var deg = function (a) { return Math.round(wrap(a) * 180 / Math.PI) + '°'; };
    var dth = Math.abs(wrap(S.odo[2] - S.truth[2])) * 180 / Math.PI;
    var vl = svl.get(), vr = svr.get(), vv = (vl + vr) / 2, w = (vr - vl) / B;
    var leg = function (stroke, dash, label) {
      return '<span><svg width="28" height="10" aria-hidden="true"><line x1="1" y1="5" x2="27" y2="5" style="stroke:' + stroke +
        ';stroke-width:2.5' + (dash ? ';stroke-dasharray:6 4' : '') + '"/></svg> ' + label + '</span>';
    };
    read.innerHTML = leg('var(--ink)', false, 'true path') + leg('var(--orange)', true, 'odometry estimate') +
      '<span><b>v</b> = ' + f(vv) + ' m/s, <b>ω</b> = ' + f(w) + ' rad/s</span>' +
      '<span><b>Time</b> ' + (S.n * H).toFixed(1) + ' s, <b>driven</b> ' + f(S.dist) + ' m</span>' +
      '<span><b>True pose</b> (' + f(S.truth[0]) + ', ' + f(S.truth[1]) + ', ' + deg(S.truth[2]) + ')</span>' +
      '<span><b>Odometry</b> (' + f(S.odo[0]) + ', ' + f(S.odo[1]) + ', ' + deg(S.odo[2]) + ')</span>' +
      '<span><b>Error</b> ' + f(err) + ' m, ' + dth.toFixed(1) + '°</span>' +
      (S.wall ? '<span><b>Pushing against the wall:</b> the wheels slip, but the encoders keep counting.</span>' : '');
  }

  var loop = K.loop(root, function (dt) {
    acc += dt * speed / H;
    var n = Math.min(600, Math.floor(acc));
    acc -= n;
    for (var i = 0; i < n; i++) step();
    draw();
  });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { v = K.view(cnv.W, cnv.H, AR[0], AR[1], AR[2], AR[3], 8); if (S) draw(); };
  cnv.onresize();
  choose(preset);

  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); }};
}};
})();
