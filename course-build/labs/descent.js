/* Lab "descent" (Module 2, Lesson 4): gradient descent on a few loss surfaces.
   p <- p - lr * grad f(p), with optional momentum v <- beta * v - lr * grad f(p); p <- p + v. */
(function () {
'use strict';
var K = window.LABS._kit;
var SURF = {
  round: {name: 'Round bowl', formula: 'f(x, y) = x² + y²', start: [4, 2], mins: [[0, 0, 'lowest point']],
    f: function (x, y) { return x * x + y * y; }, g: function (x, y) { return [2 * x, 2 * y]; }},
  stretched: {name: 'Stretched bowl', formula: 'f(x, y) = x² + 3y², the lesson’s bowl', start: [4, 2], mins: [[0, 0, 'lowest point']],
    f: function (x, y) { return x * x + 3 * y * y; }, g: function (x, y) { return [2 * x, 6 * y]; }},
  narrow: {name: 'Narrow valley', formula: 'f(x, y) = x² + 10y²', start: [4, 1.5], mins: [[0, 0, 'lowest point']],
    f: function (x, y) { return x * x + 10 * y * y; }, g: function (x, y) { return [2 * x, 20 * y]; }},
  two: {name: 'Two valleys', formula: 'f(x, y) = 0.1(x² − 4)² + 0.5y² + 0.3x', start: [3.5, 2.2], mins: [[-2.088, 0, 'deepest valley'], [1.899, 0, 'shallower valley']],
    f: function (x, y) { var a = x * x - 4; return 0.1 * a * a + 0.5 * y * y + 0.3 * x; },
    g: function (x, y) { return [0.4 * x * (x * x - 4) + 0.3, y]; }}
};
var MAX_STEPS = 2000;

window.LABS.descent = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Gradient descent', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.6, min: 260, max: 460, label: 'A loss surface drawn as a contour map, with a ball moving downhill by gradient descent'});
  var ctx = cnv.ctx, col = K.colors(), v = null;
  var heat = document.createElement('canvas');
  var S = {surf: 'stretched', p: [4, 2], vel: [0, 0], path: [], steps: 0, status: 'ready'};
  var rate = 6, acc = 0;

  var ctl = K.controls(root);
  K.select(ctl, 'Surface', Object.keys(SURF).map(function (k) { return [k, SURF[k].name]; }), S.surf, function (val) {
    S.surf = val; renderHeat(); place(SURF[val].start[0], SURF[val].start[1], true);
  });
  var lr = K.slider(ctl, {label: 'Learning rate η', min: 0.01, max: 1, step: 0.01, value: 0.1}, function () { draw(); });
  var mom = K.slider(ctl, {label: 'Momentum β', min: 0, max: 0.95, step: 0.05, value: 0}, function () { draw(); });
  K.select(ctl, 'Speed', [['2', 'Slow (2 steps/s)'], ['6', 'Normal (6 steps/s)'], ['30', 'Fast (30 steps/s)']], '6',
    function (val) { rate = +val; });
  var row = K.row(ctl);
  K.button(row, 'Step', function () { stop(); stepOnce(); draw(); });
  var runBtn = K.button(row, 'Pause', function () { if (loop.isRunning()) stop(); else run(); }, '');
  K.button(row, 'Reset', function () { var s = SURF[S.surf]; place(s.start[0], s.start[1], false); });
  var read = K.readout(root);

  function surf() { return SURF[S.surf]; }
  function run() {
    if (S.status === 'diverged' || S.status === 'converged' || S.status === 'maxed') place(S.path[0][0], S.path[0][1], false);
    S.status = 'running'; acc = 0; loop.start(); runBtn.textContent = 'Pause'; draw();
  }
  function stop() {
    loop.stop(); runBtn.textContent = 'Run';
    if (S.status === 'running') S.status = 'paused';
  }
  function place(x, y, go) {
    S.p = [x, y]; S.vel = [0, 0]; S.path = [[x, y]]; S.steps = 0; S.status = 'ready';
    if (go) run(); else { stop(); draw(); }
  }
  function stepOnce() {
    var s = surf(), g = s.g(S.p[0], S.p[1]), b = mom.get(), eta = lr.get();
    S.vel = [b * S.vel[0] - eta * g[0], b * S.vel[1] - eta * g[1]];
    var prev = S.p;
    S.p = [S.p[0] + S.vel[0], S.p[1] + S.vel[1]];
    S.steps++;
    S.path.push(S.p);
    if (S.path.length > 4000) S.path.splice(1, S.path.length - 4000);
    var f = s.f(S.p[0], S.p[1]), gn = s.g(S.p[0], S.p[1]);
    if (!isFinite(f) || Math.hypot(S.p[0], S.p[1]) > 60) S.status = 'diverged';
    else if (Math.hypot(gn[0], gn[1]) < 1e-3 && Math.hypot(S.p[0] - prev[0], S.p[1] - prev[1]) < 1e-4) S.status = 'converged';
    else if (S.steps >= MAX_STEPS) S.status = 'maxed';
    if (S.status !== 'running' && S.status !== 'paused' && S.status !== 'ready') { loop.stop(); runBtn.textContent = 'Run'; }
  }

  /* The contour map: colour by a log-scaled height, with darker lines between bands. */
  function renderHeat() {
    var W = Math.max(1, Math.round(cnv.W)), H = Math.max(1, Math.round(cnv.H)), s = surf();
    heat.width = W; heat.height = H;
    var hc = heat.getContext('2d'), img = hc.createImageData(W, H), d = img.data;
    var F = new Float64Array(W * H), lo = Infinity, hi = -Infinity, i, j, k;
    for (j = 0; j < H; j++) {
      var y = v.iy(j + 0.5);
      for (i = 0; i < W; i++) { var val = s.f(v.ix(i + 0.5), y); F[j * W + i] = val; if (val < lo) lo = val; if (val > hi) hi = val; }
    }
    var sc = Math.max(1e-9, (hi - lo) / 500), den = Math.log(1 + (hi - lo) / sc), NB = 16;
    var band = new Int16Array(W * H), T = new Float32Array(W * H);
    for (k = 0; k < W * H; k++) { var t = Math.log(1 + (F[k] - lo) / sc) / den; T[k] = t; band[k] = Math.min(NB - 1, Math.floor(t * NB)); }
    var c0 = K.rgb(col.bg2), c1 = K.rgb(col.orange), ci = K.rgb(col.ink);
    for (j = 0; j < H; j++) {
      for (i = 0; i < W; i++) {
        k = j * W + i;
        var m = 0.03 + 0.36 * T[k], edge = (i + 1 < W && band[k] !== band[k + 1]) || (j + 1 < H && band[k] !== band[k + W]);
        var e = edge ? 0.3 : 0, o = 4 * k;
        for (var ch = 0; ch < 3; ch++) {
          var base = c0[ch] + (c1[ch] - c0[ch]) * m;
          d[o + ch] = Math.round(base + (ci[ch] - base) * e);
        }
        d[o + 3] = 255;
      }
    }
    hc.putImageData(img, 0, 0);
  }

  function draw() {
    var W = cnv.W, H = cnv.H, s = surf();
    ctx.clearRect(0, 0, W, H);
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(heat, 0, 0, W, H);
    /* axes through the origin */
    ctx.strokeStyle = col.muted; ctx.lineWidth = 1; ctx.globalAlpha = 0.5; ctx.beginPath();
    ctx.moveTo(0, v.Y(0)); ctx.lineTo(W, v.Y(0)); ctx.moveTo(v.X(0), 0); ctx.lineTo(v.X(0), H); ctx.stroke();
    ctx.globalAlpha = 1;
    K.label(ctx, 'x', W - 8, v.Y(0) - 10, col.muted, {size: 13, align: 'right'});
    K.label(ctx, 'y', v.X(0) + 8, 12, col.muted, {size: 13});
    ctx.font = '600 13px ' + (K.css('--body') || 'sans-serif');
    var fw = ctx.measureText(s.formula).width;
    ctx.fillStyle = col.bg; ctx.globalAlpha = 0.85; ctx.fillRect(8, 8, fw + 16, 26); ctx.globalAlpha = 1;
    K.label(ctx, s.formula, 16, 21, col.ink, {size: 13, bold: true});
    /* minima */
    s.mins.forEach(function (m) {
      var mx = v.X(m[0]), my = v.Y(m[1]);
      ctx.strokeStyle = col.ink; ctx.lineWidth = 2; ctx.beginPath();
      ctx.moveTo(mx - 5, my - 5); ctx.lineTo(mx + 5, my + 5); ctx.moveTo(mx + 5, my - 5); ctx.lineTo(mx - 5, my + 5); ctx.stroke();
      K.label(ctx, m[2], mx, my + 18, col.ink, {size: 12, align: 'center'});
    });
    /* the path so far */
    var pts = S.path;
    ctx.strokeStyle = col.ink; ctx.lineWidth = 1.8; ctx.lineJoin = 'round'; ctx.beginPath();
    for (var i = 0; i < pts.length; i++) {
      var X = v.X(pts[i][0]), Y = v.Y(pts[i][1]);
      if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y);
    }
    ctx.stroke();
    var every = Math.max(1, Math.ceil(pts.length / 400));
    for (i = 0; i < pts.length; i += every) K.dot(ctx, v.X(pts[i][0]), v.Y(pts[i][1]), 2.6, col.ink);
    /* the next step, and the ball */
    var g = s.g(S.p[0], S.p[1]), b = mom.get(), eta = lr.get();
    var nx = S.p[0] + b * S.vel[0] - eta * g[0], ny = S.p[1] + b * S.vel[1] - eta * g[1];
    var bx = v.X(S.p[0]), by = v.Y(S.p[1]);
    if (S.status !== 'diverged' && S.status !== 'converged' && Math.hypot(v.X(nx) - bx, v.Y(ny) - by) > 6) {
      K.arrow(ctx, bx, by, v.X(nx), v.Y(ny), col.blue, 2.5, 9);
    }
    K.dot(ctx, bx, by, 8, col.orange, col.ink);

    var f = s.f(S.p[0], S.p[1]), gn = Math.hypot(g[0], g[1]);
    var fs = function (x) { return Math.abs(x) >= 1e4 || (Math.abs(x) < 1e-3 && x !== 0) ? x.toExponential(2) : K.fmt(x, 4); };
    var fp = function (x) { return Math.abs(x) >= 1e4 ? x.toExponential(2) : K.fmt(x, 3); };
    var msg = {
      ready: 'Tap or click the map to put the ball anywhere.',
      running: 'Rolling downhill. The blue arrow is the next step.',
      paused: 'Paused.',
      converged: 'Converged: the gradient is almost zero, so the steps have stopped.',
      diverged: 'Diverged: each step overshoots the valley floor and lands higher up. Lower the learning rate.',
      maxed: 'Stopped after ' + MAX_STEPS + ' steps.'
    }[S.status];
    read.innerHTML = '<span><b>Step</b> ' + S.steps + '</span>' +
      '<span><b>p</b> = (' + fp(S.p[0]) + ', ' + fp(S.p[1]) + ')</span>' +
      '<span><b>f(p)</b> = ' + fs(f) + '</span>' +
      '<span><b>|∇f|</b> = ' + fs(gn) + '</span>' +
      '<span>' + K.esc(msg) + '</span>';
  }

  var undrag = K.drag(cnv.cv, {
    down: function (px, py) { place(v.ix(px), v.iy(py), true); return false; },
    move: function () {}
  });
  var loop = K.loop(root, function (dt) {
    acc += dt * rate;
    var n = Math.min(10, Math.floor(acc));
    acc -= Math.floor(acc);
    for (var i = 0; i < n && S.status === 'running'; i++) stepOnce();
    draw();
  });
  var unTheme = K.onTheme(function () { col = K.colors(); renderHeat(); draw(); });
  cnv.onresize = function () { v = K.view(cnv.W, cnv.H, -5, 5, -3.2, 3.2, 6); renderHeat(); draw(); };
  cnv.cv.style.cursor = 'crosshair';
  cnv.onresize();
  place(S.p[0], S.p[1], true);

  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); undrag(); }};
}};
})();
