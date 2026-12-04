/* Lab "kalman" (Module 6, Lesson 3): a 1-D Kalman filter tracking a robot that moves back and forth.
   The world has its own true noise levels; the filter uses the q and r you give it. */
(function () {
'use strict';
var K = window.LABS._kit;
var WIN = 160;

window.LABS.kalman = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Kalman filter', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.56, min: 250, max: 430, label: 'Noisy measurements of a moving robot, its true position, and the Kalman estimate with a two-sigma band'});
  var ctx = cnv.ctx, col = K.colors(), rng = K.rng(11);
  var S = {sr: 0.6, sq: 0.05, fr: 0.6, fq: 0.05, speed: 2};
  var hist, k, x, mu, varr, errsM, errsK, inside, gain;

  var ctl = K.controls(root);
  var m = function (v) { return K.fmt(v, 2) + ' m'; };
  K.slider(ctl, {label: 'World: true sensor noise σ', min: 0.05, max: 2, step: 0.05, value: S.sr, fmt: m}, function (v) { S.sr = v; });
  K.slider(ctl, {label: 'World: true motion noise σ', min: 0.0, max: 0.4, step: 0.01, value: S.sq, fmt: m}, function (v) { S.sq = v; });
  var sfr = K.slider(ctl, {label: 'Filter: measurement noise √r', min: 0.02, max: 4, step: 0.02, value: S.fr, fmt: m}, function (v) { S.fr = v; clearStats(); });
  var sfq = K.slider(ctl, {label: 'Filter: process noise √q', min: 0.001, max: 1, step: 0.001, value: S.fq, fmt: function (v) { return K.fmt(v, 3) + ' m'; }}, function (v) { S.fq = v; clearStats(); });
  K.select(ctl, 'Speed', [['1', 'Slow'], ['2', 'Normal'], ['5', 'Fast']], '2', function (v) { S.speed = +v; });
  var row = K.row(ctl);
  var runBtn = K.button(row, 'Pause', function () {
    if (loop.isRunning()) { loop.stop(); runBtn.textContent = 'Run'; } else { loop.start(); runBtn.textContent = 'Pause'; }
  });
  K.button(row, 'Filter = world', function () { sfr.set(S.sr); S.fr = S.sr; sfq.set(S.sq || 0.001); S.fq = S.sq || 0.001; clearStats(); });
  K.button(row, 'Reset', function () { reset(); });
  var read = K.readout(root);

  function clearStats() { errsM = []; errsK = []; inside = []; }
  function reset() { hist = []; k = 0; x = 0; mu = 0; varr = 1; gain = 0; clearStats(); draw(); }
  function tick() {
    var u = 0.12 * Math.sin(k / 18) + 0.05 * Math.sin(k / 7.3);    /* the known command, varying */
    x += u + rng.gauss(0, S.sq);
    var z = x + rng.gauss(0, S.sr);
    mu += u; varr += S.fq * S.fq;                                  /* predict */
    gain = varr / (varr + S.fr * S.fr);                            /* update */
    mu += gain * (z - mu); varr *= 1 - gain;
    var sd = Math.sqrt(varr);
    hist.push({x: x, z: z, mu: mu, sd: sd});
    if (hist.length > WIN) hist.shift();
    errsM.push(z - x); errsK.push(mu - x); inside.push(Math.abs(mu - x) <= 2 * sd ? 1 : 0);
    if (errsM.length > 400) { errsK.shift(); errsM.shift(); inside.shift(); }   /* statistics over the last 400 steps */
    k++;
  }
  function rms(a) { var s = 0; for (var i = 0; i < a.length; i++) s += a[i] * a[i]; return a.length ? Math.sqrt(s / a.length) : 0; }

  function draw() {
    var W = cnv.W, H = cnv.H, L = 40, R = 10, T = 10, B = 24, pw = W - L - R, ph = H - T - B;
    ctx.clearRect(0, 0, W, H);
    var lo = Infinity, hi = -Infinity;
    hist.forEach(function (h) { lo = Math.min(lo, h.x - 1.5); hi = Math.max(hi, h.x + 1.5); });
    if (!hist.length) { lo = -2.5; hi = 2.5; }
    if (hi - lo < 5) { var mid = (hi + lo) / 2; lo = mid - 2.5; hi = mid + 2.5; }
    var X = function (i) { return L + pw * i / (WIN - 1); }, Y = function (v) { return T + ph * (hi - v) / (hi - lo); };
    ctx.strokeStyle = col.line; ctx.lineWidth = 1; ctx.fillStyle = col.muted; ctx.font = '11px ' + (K.css('--body') || 'system-ui');
    ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    for (var g = Math.ceil(lo); g <= hi; g++) {
      ctx.beginPath(); ctx.moveTo(L, Y(g)); ctx.lineTo(L + pw, Y(g)); ctx.stroke(); ctx.fillText(g + ' m', L - 5, Y(g));
    }
    if (hist.length > 1) {
      /* ±2σ band */
      ctx.fillStyle = 'rgba(' + K.rgb(col.orange).join(',') + ',0.18)';
      ctx.beginPath();
      hist.forEach(function (h, i) { var yy = Y(h.mu + 2 * h.sd); if (i) ctx.lineTo(X(i), yy); else ctx.moveTo(X(i), yy); });
      for (var i = hist.length - 1; i >= 0; i--) ctx.lineTo(X(i), Y(hist[i].mu - 2 * hist[i].sd));
      ctx.closePath(); ctx.fill();
      /* measurements */
      ctx.fillStyle = col.muted;
      hist.forEach(function (h, i) { var yy = Y(h.z); if (yy > T && yy < T + ph) { ctx.beginPath(); ctx.arc(X(i), yy, 2.2, 0, 2 * Math.PI); ctx.fill(); } });
      var line = function (key, color, w) {
        ctx.strokeStyle = color; ctx.lineWidth = w; ctx.beginPath();
        hist.forEach(function (h, i) { if (i) ctx.lineTo(X(i), Y(h[key])); else ctx.moveTo(X(i), Y(h[key])); }); ctx.stroke();
      };
      line('x', col.ink, 2); line('mu', col.orange, 2.4);
    }
    K.label(ctx, '— truth', L + 6, T + 10, col.ink, {size: 12, bold: true});
    K.label(ctx, '— Kalman estimate ± 2σ', L + 70, T + 10, col.orangeD, {size: 12, bold: true});
    K.label(ctx, '• measurements', L + 240, T + 10, col.muted, {size: 12, bold: true});
    K.label(ctx, 'time →', L + pw, H - 9, col.muted, {size: 11, align: 'right'});
    var n = errsK.length, nin = inside.reduce(function (a, b) { return a + b; }, 0);
    read.innerHTML = '<span><b>Kalman gain K</b> = ' + K.fmt(gain, 3) + '</span>' +
      '<span><b>RMS error</b>: measurements ' + K.fmt(rms(errsM), 3) + ' m, estimate ' + K.fmt(rms(errsK), 3) + ' m</span>' +
      '<span><b>truth inside ±2σ</b>: ' + (n ? Math.round(100 * nin / n) : 0) + '% (aim for about 95%)</span>';
  }

  var loop = K.loop(root, function (dt) {
    var steps = Math.max(1, Math.round(S.speed * dt * 30));
    for (var i = 0; i < steps; i++) tick();
    draw();
  });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = draw;
  reset();
  loop.start();
  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); }};
}};
})();
