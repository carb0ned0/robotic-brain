/* Lab "bayes" (Module 6, Lesson 2): a histogram (Bayes) filter localizes a robot in a corridor of doors.
   Each step: the robot moves one cell (with motion noise), looks (door or wall, sometimes wrong), and the
   belief is predicted then updated. Click the corridor to kidnap the robot. */
(function () {
'use strict';
var K = window.LABS._kit;
var N = 30;
var MAPS = {
  hotel: [2, 6, 7, 15, 21, 22, 26],
  symmetric: [3, 4, 9, 18, 19, 24],
  sparse: [11]
};

window.LABS.bayes = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Corridor localization', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.55, min: 240, max: 420, label: 'A corridor with doors, the robot, and its belief about where it is as a bar chart'});
  var ctx = cnv.ctx, col = K.colors(), rng = K.rng(3);
  var S = {map: 'hotel', acc: 0.85, noise: 0.1};
  var doors, belief, truth, steps, last, flash = 0;

  var ctl = K.controls(root);
  K.select(ctl, 'Corridor', [['hotel', 'Hotel: irregular doors'], ['symmetric', 'Repeating pattern'], ['sparse', 'Only one door']], S.map,
    function (v) { S.map = v; reset(); });
  K.slider(ctl, {label: 'Sensor accuracy', min: 0.5, max: 0.99, step: 0.01, value: S.acc, fmt: function (x) { return Math.round(x * 100) + '%'; }},
    function (x) { S.acc = x; });
  K.slider(ctl, {label: 'Motion noise', min: 0, max: 0.3, step: 0.01, value: S.noise, fmt: function (x) { return Math.round(x * 100) + '%'; }},
    function (x) { S.noise = x; });
  var row = K.row(ctl);
  K.button(row, 'Step', function () { loop.stop(); runBtn.textContent = 'Run'; step(); });
  var runBtn = K.button(row, 'Run', function () {
    if (loop.isRunning()) { loop.stop(); runBtn.textContent = 'Run'; } else { loop.start(); runBtn.textContent = 'Pause'; }
  });
  K.button(row, 'Reset', function () { reset(); });
  var read = K.readout(root);

  function isDoor(c) { return doors.indexOf(c) >= 0; }
  function reset() {
    doors = MAPS[S.map]; belief = []; for (var i = 0; i < N; i++) belief.push(1 / N);
    truth = Math.floor(rng.next() * N); steps = 0; last = null; draw();
  }
  function step() {
    /* the real robot moves 1 cell, sometimes 0 or 2 */
    var r = rng.next(), move = r < S.noise / 2 ? 0 : (r < S.noise ? 2 : 1);
    truth = (truth + move) % N;
    var correct = rng.next() < S.acc, saw = correct ? isDoor(truth) : !isDoor(truth);
    /* predict: shift by 1 and blur with the motion model */
    var nb = []; for (var i = 0; i < N; i++) nb.push(0);
    for (var c = 0; c < N; c++) {
      nb[(c + 1) % N] += belief[c] * (1 - S.noise);
      nb[c] += belief[c] * S.noise / 2;
      nb[(c + 2) % N] += belief[c] * S.noise / 2;
    }
    /* update: multiply by the likelihood of the reading, normalise */
    var tot = 0;
    for (c = 0; c < N; c++) { nb[c] *= (isDoor(c) === saw) ? S.acc : 1 - S.acc; tot += nb[c]; }
    for (c = 0; c < N; c++) nb[c] /= tot;
    belief = nb; steps++; last = {saw: saw, correct: correct}; flash = 1;
    draw();
  }

  var X0, CW;
  function draw() {
    var W = cnv.W, H = cnv.H;
    ctx.clearRect(0, 0, W, H);
    X0 = 12; CW = (W - 24) / N;
    var cy = 18, ch = 46;
    /* corridor wall with doors */
    ctx.fillStyle = col.bg2; ctx.fillRect(X0, cy, CW * N, ch);
    ctx.strokeStyle = col.line2; ctx.lineWidth = 1; ctx.strokeRect(X0, cy, CW * N, ch);
    for (var c = 0; c < N; c++) {
      if (isDoor(c)) {
        ctx.fillStyle = col.blue; ctx.globalAlpha = 0.75;
        ctx.fillRect(X0 + c * CW + CW * 0.15, cy + 6, CW * 0.7, ch - 12);
        ctx.globalAlpha = 1;
        K.dot(ctx, X0 + c * CW + CW * 0.7, cy + ch / 2, 1.8, col.yellow || col.bg);
      }
    }
    /* the robot, below the wall */
    var rx = X0 + (truth + 0.5) * CW, ry = cy + ch + 16;
    ctx.fillStyle = col.orange; ctx.strokeStyle = col.ink; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.arc(rx, ry, Math.min(11, CW * 0.45), 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(rx + 4, ry - 4); ctx.lineTo(rx + 9, ry); ctx.lineTo(rx + 4, ry + 4); ctx.fillStyle = col.ink; ctx.fill();
    if (last) {
      ctx.strokeStyle = last.correct ? col.green : col.red; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(rx, ry - 11); ctx.lineTo(rx, cy + ch); ctx.stroke(); ctx.setLineDash([]);
      K.label(ctx, '"' + (last.saw ? 'door' : 'wall') + '"' + (last.correct ? '' : ' (wrong!)'), Math.min(W - 70, Math.max(40, rx)), ry + 22,
        last.correct ? col.ink : col.red, {size: 12, bold: true, align: 'center'});
    }
    /* belief bars */
    var by = ry + 40, bh = H - by - 22, maxp = Math.max(0.25, Math.max.apply(null, belief));
    ctx.strokeStyle = col.line; ctx.beginPath(); ctx.moveTo(X0, by + bh); ctx.lineTo(X0 + CW * N, by + bh); ctx.stroke();
    var best = belief.indexOf(Math.max.apply(null, belief));
    for (c = 0; c < N; c++) {
      var h = bh * belief[c] / maxp;
      ctx.fillStyle = c === truth ? col.orange : (c === best ? col.orangeD : col.ink);
      ctx.globalAlpha = c === truth || c === best ? 0.95 : 0.55;
      ctx.fillRect(X0 + c * CW + 1, by + bh - h, CW - 2, h);
    }
    ctx.globalAlpha = 1;
    ctx.strokeStyle = col.muted; ctx.setLineDash([4, 4]);
    var yu = by + bh - bh * (1 / N) / maxp;
    ctx.beginPath(); ctx.moveTo(X0, yu); ctx.lineTo(X0 + CW * N, yu); ctx.stroke(); ctx.setLineDash([]);
    K.label(ctx, 'uniform', X0 + 2, yu - 8, col.muted, {size: 11});
    K.label(ctx, 'belief P(cell)', X0, by - 8, col.ink, {size: 12, bold: true});
    K.label(ctx, '■ true cell', X0 + 110, by - 8, col.orange, {size: 12, bold: true});
    K.label(ctx, '■ most likely', X0 + 200, by - 8, col.orangeD, {size: 12, bold: true});
    K.label(ctx, 'click the corridor to kidnap the robot', X0 + CW * N, H - 9, col.muted, {size: 11, align: 'right'});
    read.innerHTML = '<span><b>steps</b> ' + steps + '</span>' +
      '<span><b>P(true cell)</b> = ' + K.fmt(belief[truth], 2) + '</span>' +
      '<span><b>most likely</b> cell ' + best + (best === truth ? ' ✓' : ' (truth: ' + truth + ')') + '</span>';
  }

  var undrag = K.drag(cnv.cv, {
    down: function (px, py) {
      if (py > 110) return false;
      var c = Math.floor((px - X0) / CW);
      if (c >= 0 && c < N) { truth = c; last = null; draw(); }
    },
    move: function () {}, up: function () {}
  });
  var acc = 0;
  var loop = K.loop(root, function (dt) { acc += dt; if (acc > 0.45) { acc = 0; step(); } });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = draw;
  reset();
  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); undrag(); }};
}};
})();
