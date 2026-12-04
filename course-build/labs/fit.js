/* Lab "fit" (Module 9, Lesson 2): click to add data, then watch gradient descent fit a polynomial.
   Top: the data and the current curve. Bottom: training and validation loss over epochs (log scale). */
(function () {
'use strict';
var K = window.LABS._kit;

window.LABS.fit = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Model fitting', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.72, min: 260, max: 520, label: 'Data points and a curve fitted by gradient descent, with a loss chart below'});
  var ctx = cnv.ctx, col = K.colors(), vTop = null, split = 0.7;
  var pts = [], w = [], hist = [], epoch = 0, diverged = false;
  var S = {deg: 3, lrExp: -0.5, hold: 'no'};
  var rng = K.rng(3);

  var ctl = K.controls(root);
  var degS = K.slider(ctl, {label: 'Polynomial degree', min: 1, max: 9, step: 1, value: S.deg, fmt: function (x) { return Math.round(x) + ''; }}, function (x) { S.deg = Math.round(x); resetW(); });
  K.slider(ctl, {label: 'Learning rate', min: -3, max: 0.3, step: 0.05, value: S.lrExp, fmt: function (x) { return K.fmt(Math.pow(10, x), Math.pow(10, x) < 0.01 ? 4 : 3); }}, function (x) { S.lrExp = x; diverged = false; });
  K.select(ctl, 'Hold out every third point', [['no', 'No: train on all points'], ['yes', 'Yes: blue points are validation']], S.hold, function (x) { S.hold = x; resetW(); });
  var row = K.row(ctl);
  var runBtn = K.button(row, 'Train', function () { toggle(); }, '');
  K.button(row, 'Solve exactly', function () { solveExact(); });
  K.button(row, 'Reset weights', function () { resetW(); });
  K.button(row, 'Sample data', function () { sample(); });
  K.button(row, 'Clear points', function () { pts = []; resetW(); });
  var read = K.readout(root);

  function toggle() {
    if (loop.isRunning()) { loop.stop(); runBtn.textContent = 'Train'; }
    else { if (diverged) resetW(); loop.start(); runBtn.textContent = 'Pause'; }
  }
  function isVal(i) { return S.hold === 'yes' && i % 3 === 2; }
  function phi(x) { var u = 2 * x - 1, out = [1], p = 1; for (var k = 1; k <= S.deg; k++) { p *= u; out.push(p); } return out; }
  function predict(x) { var f = phi(x), s = 0; for (var k = 0; k < f.length; k++) s += w[k] * f[k]; return s; }
  function losses() {
    var tr = 0, nt = 0, va = 0, nv = 0;
    pts.forEach(function (p, i) { var e = predict(p[0]) - p[1]; if (isVal(i)) { va += e * e; nv++; } else { tr += e * e; nt++; } });
    return [nt ? tr / nt : NaN, nv ? va / nv : NaN];
  }
  function resetW() { w = []; for (var k = 0; k <= S.deg; k++) w.push(0); hist = []; epoch = 0; diverged = false; draw(); }
  function step() {
    var train = pts.filter(function (p, i) { return !isVal(i); });
    if (!train.length) return;
    var g = w.map(function () { return 0; }), lr = Math.pow(10, S.lrExp);
    train.forEach(function (p) { var f = phi(p[0]), e = predict(p[0]) - p[1]; for (var k = 0; k < f.length; k++) g[k] += 2 * e * f[k] / train.length; });
    for (var k = 0; k < w.length; k++) w[k] -= lr * g[k];
    epoch++;
    var L = losses();
    if (!isFinite(L[0]) || L[0] > 1e6) { diverged = true; loop.stop(); runBtn.textContent = 'Train'; return; }
    if (epoch % 5 === 0 || epoch < 50) hist.push([epoch, L[0], L[1]]);
    if (hist.length > 600) hist = hist.filter(function (h, i) { return i % 2 === 0; });
  }
  function solveExact() {
    var train = pts.filter(function (p, i) { return !isVal(i); }), n = S.deg + 1;
    if (!train.length) return;
    var A = [], b = [];
    for (var i = 0; i < n; i++) { A.push(new Array(n + 1).fill(0)); }
    train.forEach(function (p) { var f = phi(p[0]); for (var i2 = 0; i2 < n; i2++) { for (var j = 0; j < n; j++) A[i2][j] += f[i2] * f[j]; A[i2][n] += f[i2] * p[1]; } });
    for (i = 0; i < n; i++) A[i][i] += 1e-9;
    for (var c = 0; c < n; c++) {
      var piv = c; for (var r = c + 1; r < n; r++) if (Math.abs(A[r][c]) > Math.abs(A[piv][c])) piv = r;
      var t = A[c]; A[c] = A[piv]; A[piv] = t;
      for (r = 0; r < n; r++) if (r !== c) { var fct = A[r][c] / A[c][c]; for (var k = c; k <= n; k++) A[r][k] -= fct * A[c][k]; }
    }
    w = A.map(function (rw, i3) { return rw[n] / rw[i3]; });
    diverged = false; epoch = 0; hist = [];
    var L = losses(); hist.push([0, L[0], L[1]]);
    loop.stop(); runBtn.textContent = 'Train'; draw();
  }
  function sample() {
    pts = [];
    for (var i = 0; i < 15; i++) { var x = 0.04 + 0.92 * i / 14 + rng.gauss(0, 0.01); pts.push([x, 0.5 + 0.3 * Math.sin(5.5 * x - 0.4) + rng.gauss(0, 0.05)]); }
    resetW();
  }

  function draw() {
    if (!vTop) return;
    var W = cnv.W, H = cnv.H, hTop = H * split;
    ctx.clearRect(0, 0, W, H);
    K.grid(ctx, vTop, 0, 1, 0, 1, 0.1, col.line);
    ctx.strokeStyle = col.line2; ctx.lineWidth = 1; ctx.strokeRect(vTop.X(0), vTop.Y(1), vTop.X(1) - vTop.X(0), vTop.Y(0) - vTop.Y(1));
    /* curve */
    ctx.save(); ctx.beginPath(); ctx.rect(vTop.X(0), vTop.Y(1), vTop.X(1) - vTop.X(0), vTop.Y(0) - vTop.Y(1)); ctx.clip();
    ctx.strokeStyle = col.orange; ctx.lineWidth = 2.5; ctx.beginPath();
    for (var i = 0; i <= 200; i++) { var x = i / 200, y = predict(x); if (i) ctx.lineTo(vTop.X(x), vTop.Y(y)); else ctx.moveTo(vTop.X(x), vTop.Y(y)); }
    ctx.stroke(); ctx.restore();
    pts.forEach(function (p, j) { K.dot(ctx, vTop.X(p[0]), vTop.Y(p[1]), 5, isVal(j) ? col.blue : col.ink, isVal(j) ? null : null); });
    if (!pts.length) K.label(ctx, 'Click or tap here to add data points', (vTop.X(0) + vTop.X(1)) / 2, vTop.Y(0.5), col.muted, {align: 'center', size: 14});
    /* loss chart */
    var x0 = 46, x1 = W - 12, y0 = H - 22, y1 = hTop + 18;
    ctx.strokeStyle = col.line2; ctx.strokeRect(x0, y1, x1 - x0, y0 - y1);
    K.label(ctx, 'loss (MSE, log scale) by epoch', x0, y1 - 9, col.muted, {size: 12});
    if (hist.length > 1) {
      var lo = -5, hi = 1, eMax = hist[hist.length - 1][0] || 1;
      var X = function (e) { return x0 + (x1 - x0) * e / eMax; }, Y = function (l) { var v = Math.log10(Math.max(1e-5, l)); return y0 - (y0 - y1) * (Math.min(hi, Math.max(lo, v)) - lo) / (hi - lo); };
      [-4, -2, 0].forEach(function (p) { K.label(ctx, '1e' + p, x0 - 6, Y(Math.pow(10, p)), col.muted, {size: 10, align: 'right'}); });
      [[1, col.orange], [2, col.blue]].forEach(function (s) {
        ctx.strokeStyle = s[1]; ctx.lineWidth = 2; ctx.beginPath(); var started = false;
        hist.forEach(function (h) { if (!isFinite(h[s[0]])) return; if (started) ctx.lineTo(X(h[0]), Y(h[s[0]])); else { ctx.moveTo(X(h[0]), Y(h[s[0]])); started = true; } });
        ctx.stroke();
      });
      K.label(ctx, 'epoch ' + eMax, x1, y0 + 12, col.muted, {size: 10, align: 'right'});
    }
    var L = losses();
    read.innerHTML = '<span><b>epoch</b> ' + epoch + '</span>' +
      '<span><b style="color:' + col.orange + '">training MSE</b> ' + (isFinite(L[0]) ? K.fmt(L[0], 4) : '—') + '</span>' +
      '<span><b style="color:' + col.blue + '">validation MSE</b> ' + (isFinite(L[1]) ? K.fmt(L[1], 4) : (S.hold === 'yes' ? '— (add more points)' : 'off')) + '</span>' +
      (diverged ? '<span><b>Diverged!</b> The loss blew up: lower the learning rate and press Train.</span>' : '');
  }

  var undrag = K.drag(cnv.cv, {
    down: function (px, py) {
      if (!vTop || py > cnv.H * split) return false;
      var x = vTop.ix(px), y = vTop.iy(py);
      if (x < 0 || x > 1 || y < 0 || y > 1) return false;
      pts.push([x, y]); draw();
      return false;
    },
    move: function () {}
  });
  var loop = K.loop(root, function () { for (var i = 0; i < 25 && !diverged; i++) step(); draw(); });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { vTop = K.view(cnv.W, cnv.H * split, 0, 1, 0, 1, 16); draw(); };
  sample();
  cnv.onresize();
  degS.set(S.deg);
  return {destroy: function () { undrag(); loop.destroy(); cnv.destroy(); unTheme(); }};
}};
})();
