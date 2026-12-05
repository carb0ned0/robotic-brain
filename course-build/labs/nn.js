/* Lab "nn" (Module 10, Lesson 4): train a small neural network live on a 2-D dataset.
   Left: the data and the network's decision regions. Bottom strip: training loss over steps.
   The network is one or two hidden layers of tanh units with a sigmoid output, trained with
   full-batch gradient descent: plain SGD, SGD with momentum, or Adam. */
(function () {
'use strict';
var K = window.LABS._kit;

window.LABS.nn = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Neural network playground', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.78, min: 280, max: 560, label: 'A 2-D dataset of orange and blue points, with the regions the network assigns to each class'});
  var ctx = cnv.ctx, col = K.colors(), v = null, split = 0.8;
  var S = {data: 'ring', hidden: 6, layers: 1, opt: 'adam', lrExp: -1.3, noise: 0.15};
  var pts = [], net = null, steps = 0, hist = [], rng = K.rng(11);

  var ctl = K.controls(root);
  K.select(ctl, 'Dataset', [['blobs', 'Two blobs (a straight line works)'], ['ring', 'Ring (needs a curve)'], ['xor', 'XOR quadrants'], ['spiral', 'Two spirals (hard)']], S.data, function (x) { S.data = x; makeData(); reset(); });
  K.slider(ctl, {label: 'Hidden units per layer', min: 1, max: 16, step: 1, value: S.hidden, fmt: function (x) { return Math.round(x) + ''; }}, function (x) { S.hidden = Math.round(x); reset(); });
  K.select(ctl, 'Hidden layers', [['0', 'None (a linear model)'], ['1', 'One'], ['2', 'Two']], String(S.layers), function (x) { S.layers = +x; reset(); });
  K.select(ctl, 'Optimizer', [['sgd', 'Plain gradient descent'], ['mom', 'Momentum (0.9)'], ['adam', 'Adam']], S.opt, function (x) { S.opt = x; resetOpt(); });
  K.slider(ctl, {label: 'Learning rate', min: -3, max: 0.5, step: 0.05, value: S.lrExp, fmt: function (x) { var r = Math.pow(10, x); return K.fmt(r, r < 0.01 ? 4 : 3); }}, function (x) { S.lrExp = x; });
  var row = K.row(ctl);
  var runBtn = K.button(row, 'Train', function () { toggle(); }, '');
  K.button(row, 'Step ×10', function () { for (var i = 0; i < 10; i++) step(); draw(); });
  K.button(row, 'New weights', function () { reset(); });
  K.button(row, 'New data', function () { makeData(); reset(); });
  var read = K.readout(root);

  function toggle() { if (loop.isRunning()) { loop.stop(); runBtn.textContent = 'Train'; } else { loop.start(); runBtn.textContent = 'Pause'; } }

  /* ---------- data ---------- */
  function makeData() {
    pts = [];
    var n = 160, g = function () { return rng.gauss(0, S.noise); };
    for (var i = 0; i < n; i++) {
      var c = i % 2, x, y;
      if (S.data === 'blobs') { x = (c ? 0.5 : -0.5) + g() * 2; y = (c ? 0.4 : -0.4) + g() * 2; }
      else if (S.data === 'ring') { var a = rng.next() * 2 * Math.PI, r = c ? 0.25 * rng.next() + g() * 0.5 : 0.7 + g(); x = r * Math.cos(a); y = r * Math.sin(a); }
      else if (S.data === 'xor') { x = rng.next() * 1.8 - 0.9; y = rng.next() * 1.8 - 0.9; c = (x > 0) === (y > 0) ? 1 : 0; x += g() * 0.3; y += g() * 0.3; }
      else { var t = (i >> 1) / (n / 2) * 2.6 * Math.PI + 0.4, rr = 0.1 + 0.8 * t / (2.6 * Math.PI + 0.4), ph = c ? Math.PI : 0; x = rr * Math.cos(t + ph) + g() * 0.2; y = rr * Math.sin(t + ph) + g() * 0.2; }
      pts.push([Math.max(-1, Math.min(1, x)), Math.max(-1, Math.min(1, y)), c]);
    }
  }

  /* ---------- network ---------- */
  function reset() {
    var sizes = [2]; for (var l = 0; l < S.layers; l++) sizes.push(S.hidden); sizes.push(1);
    net = {sizes: sizes, W: [], b: []};
    for (var k = 0; k < sizes.length - 1; k++) {
      var W = [], sc = Math.sqrt(1 / sizes[k]);
      for (var j = 0; j < sizes[k + 1]; j++) { var rowW = []; for (var i = 0; i < sizes[k]; i++) rowW.push(rng.gauss(0, sc)); W.push(rowW); }
      net.W.push(W); net.b.push(new Array(sizes[k + 1]).fill(0));
    }
    steps = 0; hist = []; resetOpt(); draw();
  }
  function resetOpt() { net.m = zeros(); net.v = zeros(); net.t = 0; }
  function zeros() { return {W: net.W.map(function (W) { return W.map(function (r) { return r.map(function () { return 0; }); }); }), b: net.b.map(function (b) { return b.map(function () { return 0; }); })}; }
  function forward(x, keep) {
    var a = [x], h = x;
    for (var k = 0; k < net.W.length; k++) {
      var W = net.W[k], b = net.b[k], out = [];
      for (var j = 0; j < W.length; j++) { var z = b[j]; for (var i = 0; i < h.length; i++) z += W[j][i] * h[i]; out.push(k < net.W.length - 1 ? Math.tanh(z) : z); }
      h = out; if (keep) a.push(h);
    }
    return keep ? a : h[0];
  }
  function lossAcc() {
    var L = 0, ok = 0;
    pts.forEach(function (p) { var z = forward([p[0], p[1]]), y = p[2]; L += Math.max(z, 0) - z * y + Math.log(1 + Math.exp(-Math.abs(z))); if ((z > 0 ? 1 : 0) === y) ok++; });
    return [L / pts.length, ok / pts.length];
  }
  function step() {
    var g = zeros(), n = pts.length;
    pts.forEach(function (p) {
      var a = forward([p[0], p[1]], true), z = a[a.length - 1][0];
      var d = [(1 / (1 + Math.exp(-z)) - p[2]) / n];
      for (var k = net.W.length - 1; k >= 0; k--) {
        var W = net.W[k], prev = a[k], dPrev = new Array(prev.length).fill(0);
        for (var j = 0; j < W.length; j++) {
          g.b[k][j] += d[j];
          for (var i = 0; i < prev.length; i++) { g.W[k][j][i] += d[j] * prev[i]; dPrev[i] += d[j] * W[j][i]; }
        }
        if (k > 0) d = dPrev.map(function (dv, i) { return dv * (1 - prev[i] * prev[i]); });
      }
    });
    var lr = Math.pow(10, S.lrExp); net.t++;
    var upd = function (P, G, M, V) {
      for (var j = 0; j < P.length; j++) {
        if (Array.isArray(P[j])) { upd(P[j], G[j], M[j], V[j]); continue; }
        if (S.opt === 'sgd') P[j] -= lr * G[j];
        else if (S.opt === 'mom') { M[j] = 0.9 * M[j] + G[j]; P[j] -= lr * M[j]; }
        else { M[j] = 0.9 * M[j] + 0.1 * G[j]; V[j] = 0.999 * V[j] + 0.001 * G[j] * G[j]; P[j] -= lr * (M[j] / (1 - Math.pow(0.9, net.t))) / (Math.sqrt(V[j] / (1 - Math.pow(0.999, net.t))) + 1e-8); }
      }
    };
    upd(net.W, g.W, net.m.W, net.v.W); upd(net.b, g.b, net.m.b, net.v.b);
    steps++;
    if (steps % 5 === 0 || steps < 20) { var la = lossAcc(); hist.push([steps, la[0]]); if (hist.length > 400) hist = hist.filter(function (h, i) { return i % 2 === 0; }); }
  }

  /* ---------- drawing ---------- */
  function draw() {
    if (!v || !net) return;
    var W = cnv.W, H = cnv.H, top = H * split;
    ctx.clearRect(0, 0, W, H);
    var o = K.rgb(col.orange), bl = K.rgb(col.blue), bg = K.rgb(col.bg);
    var N = 56, x0 = v.X(-1), x1 = v.X(1), y0 = v.Y(1), y1 = v.Y(-1), cw = (x1 - x0) / N, chh = (y1 - y0) / N;
    for (var gx = 0; gx < N; gx++) {
      for (var gy = 0; gy < N; gy++) {
        var x = -1 + (gx + 0.5) * 2 / N, y = 1 - (gy + 0.5) * 2 / N, p = 1 / (1 + Math.exp(-forward([x, y])));
        var c = p > 0.5 ? o : bl, a = Math.min(1, Math.abs(p - 0.5) * 2) * 0.42 + 0.06;
        ctx.fillStyle = 'rgb(' + [0, 1, 2].map(function (k) { return Math.round(bg[k] + (c[k] - bg[k]) * a); }).join(',') + ')';
        ctx.fillRect(x0 + gx * cw, y0 + gy * chh, cw + 1, chh + 1);
      }
    }
    ctx.strokeStyle = col.line2; ctx.lineWidth = 1; ctx.strokeRect(x0, y0, x1 - x0, y1 - y0);
    pts.forEach(function (pt) { K.dot(ctx, v.X(pt[0]), v.Y(pt[1]), 4.2, pt[2] ? col.orange : col.blue, col.bg); });
    /* loss strip */
    var lx0 = 46, lx1 = W - 12, ly0 = H - 18, ly1 = top + 20;
    ctx.strokeStyle = col.line2; ctx.strokeRect(lx0, ly1, lx1 - lx0, ly0 - ly1);
    K.label(ctx, 'training loss (cross-entropy) by step', lx0, ly1 - 8, col.muted, {size: 12});
    if (hist.length > 1) {
      var sMax = hist[hist.length - 1][0], lMax = Math.max(0.75, hist[0][1]);
      ctx.strokeStyle = col.orange; ctx.lineWidth = 2; ctx.beginPath();
      hist.forEach(function (h, i) { var X = lx0 + (lx1 - lx0) * h[0] / sMax, Y = ly0 - (ly0 - ly1) * Math.min(1, h[1] / lMax); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); });
      ctx.stroke();
      K.label(ctx, K.fmt(lMax, 2), lx0 - 6, ly1 + 4, col.muted, {size: 10, align: 'right'});
      K.label(ctx, '0', lx0 - 6, ly0, col.muted, {size: 10, align: 'right'});
    }
    var la = lossAcc(), nPar = 0;
    net.W.forEach(function (Wk, k) { nPar += Wk.length * Wk[0].length + net.b[k].length; });
    read.innerHTML = '<span><b>step</b> ' + steps + '</span><span><b>loss</b> ' + (isFinite(la[0]) ? K.fmt(la[0], 3) : '—') + '</span>' +
      '<span><b>accuracy</b> ' + Math.round(la[1] * 100) + '%</span><span><b>parameters</b> ' + nPar + '</span>' +
      '<span><b>network</b> ' + net.sizes.join(' → ') + '</span>';
  }

  var loop = K.loop(root, function () { for (var i = 0; i < 4; i++) step(); draw(); });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { v = K.view(cnv.W, cnv.H * split, -1, 1, -1, 1, 12); draw(); };
  makeData(); reset(); cnv.onresize();
  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); }};
}};
})();
