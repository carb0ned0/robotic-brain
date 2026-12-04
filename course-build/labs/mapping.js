/* Lab "mapping" (Module 7, Lesson 2): log-odds occupancy grid mapping with known poses.
   The robot drives a loop through a hidden floor plan; each beam frees the cells it crosses and marks the hit cell. */
(function () {
'use strict';
var K = window.LABS._kit;
var SUB = 2, MAXR = 8, LOCC = Math.log(0.7 / 0.3), LFREE = Math.log(0.4 / 0.6), CLAMP = 4;

window.LABS.mapping = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Occupancy mapping', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.56, min: 230, max: 460, label: 'An occupancy grid map being built from lidar rays as a robot explores'});
  var ctx = cnv.ctx, col = K.colors(), rng = K.rng(9), v = null;
  var G = K.GridWorld(K.FLOOR), route = K.FLOOR_ROUTE;
  var S = {beams: 36, noise: 'off', truth: 'off'};
  var GW = G.W * SUB, GH = G.H * SUB, L, robot, wp, rays, steps;

  var ctl = K.controls(root);
  K.slider(ctl, {label: 'Beams', min: 4, max: 90, step: 1, value: S.beams, fmt: function (x) { return Math.round(x) + ''; }}, function (x) { S.beams = x; });
  K.select(ctl, 'Lidar', [['off', 'Clean'], ['on', 'Noisy lidar (+ random returns)']], 'off', function (x) { S.noise = x; });
  K.select(ctl, 'Show the true walls', [['off', 'No'], ['on', 'Yes, faintly']], 'off', function (x) { S.truth = x; draw(); });
  var row = K.row(ctl);
  var runBtn = K.button(row, 'Start', function () {
    if (loop.isRunning()) { loop.stop(); runBtn.textContent = 'Start'; } else { loop.start(); runBtn.textContent = 'Pause'; }
  });
  K.button(row, 'Reset', function () { reset(); });
  var read = K.readout(root);

  function reset() {
    L = []; for (var i = 0; i < GH; i++) { L.push(new Float32Array(GW)); }
    robot = {x: route[0][0], y: route[0][1], th: 0}; wp = 1; rays = []; steps = 0;
    scan(); draw();
  }
  function bump(c, r, d) { if (c >= 0 && r >= 0 && c < GW && r < GH) L[r][c] = Math.max(-CLAMP, Math.min(CLAMP, L[r][c] + d)); }
  function line(c0, r0, c1, r1) {
    var out = [], dc = Math.abs(c1 - c0), dr = -Math.abs(r1 - r0), sc = c0 < c1 ? 1 : -1, sr = r0 < r1 ? 1 : -1, err = dc + dr;
    for (var guard = 0; guard < 400; guard++) {
      out.push([c0, r0]);
      if (c0 === c1 && r0 === r1) break;
      var e2 = 2 * err;
      if (e2 >= dr) { err += dr; c0 += sc; }
      if (e2 <= dc) { err += dc; r0 += sr; }
    }
    return out;
  }
  function scan() {
    rays = [];
    var n = Math.round(S.beams), c0 = Math.floor(robot.x * SUB), r0 = Math.floor(robot.y * SUB);
    for (var k = 0; k < n; k++) {
      var a = robot.th + 2 * Math.PI * k / n, d = G.ray(robot.x, robot.y, a, MAXR);
      if (S.noise === 'on') {
        if (rng.next() < 0.05) d = rng.next() * MAXR;
        else if (d < MAXR) d = Math.max(0, d + rng.gauss(0, 0.15));
      }
      var hit = d < MAXR, ex = robot.x + Math.min(d, MAXR) * Math.cos(a), ey = robot.y + Math.min(d, MAXR) * Math.sin(a);
      /* nudge the end point a hair along the ray so a hit lands inside the wall cell */
      var hx = ex + 0.01 * Math.cos(a), hy = ey + 0.01 * Math.sin(a);
      var cells = line(c0, r0, Math.floor(hx * SUB), Math.floor(hy * SUB));
      for (var i = 0; i < cells.length - (hit ? 1 : 0); i++) bump(cells[i][0], cells[i][1], LFREE);
      if (hit) bump(cells[cells.length - 1][0], cells[cells.length - 1][1], LOCC);
      rays.push([ex, ey, hit]);
    }
  }
  function step() {
    var t = route[wp], dx = t[0] - robot.x, dy = t[1] - robot.y, dist = Math.hypot(dx, dy);
    if (dist < 0.2) { wp = (wp + 1) % route.length; return; }
    var want = Math.atan2(dy, dx), err = Math.atan2(Math.sin(want - robot.th), Math.cos(want - robot.th));
    robot.th += Math.max(-0.4, Math.min(0.4, err));
    if (Math.abs(err) < 0.5) { var d = Math.min(0.2, dist); robot.x += d * Math.cos(robot.th); robot.y += d * Math.sin(robot.th); }
    scan(); steps++;
  }

  function draw() {
    if (!v) return;
    var W = cnv.W, H = cnv.H, cs = v.s / SUB, known = 0;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = col.bg2; ctx.fillRect(v.X(0), v.Y(G.H), G.W * v.s, G.H * v.s);
    var ink = K.rgb(col.ink), bg = K.rgb(col.bg);
    for (var r = 0; r < GH; r++) for (var c = 0; c < GW; c++) {
      var l = L[r][c];
      if (Math.abs(l) < 0.05) continue;
      known++;
      var p = 1 - 1 / (1 + Math.exp(l));
      var m = function (a, b) { return Math.round(b + (a - b) * p); };
      ctx.fillStyle = 'rgb(' + m(ink[0], bg[0]) + ',' + m(ink[1], bg[1]) + ',' + m(ink[2], bg[2]) + ')';
      ctx.fillRect(v.X(c / SUB), v.Y((r + 1) / SUB), cs + 0.5, cs + 0.5);
    }
    if (S.truth === 'on') {
      ctx.strokeStyle = col.red; ctx.globalAlpha = 0.5; ctx.lineWidth = 1;
      for (r = 0; r < G.H; r++) for (c = 0; c < G.W; c++) if (G.cells[r][c]) ctx.strokeRect(v.X(c) + 1, v.Y(r + 1) + 1, v.s - 2, v.s - 2);
      ctx.globalAlpha = 1;
    }
    ctx.strokeStyle = 'rgba(' + K.rgb(col.orange).join(',') + ',0.4)'; ctx.lineWidth = 1;
    rays.forEach(function (ry) { ctx.beginPath(); ctx.moveTo(v.X(robot.x), v.Y(robot.y)); ctx.lineTo(v.X(ry[0]), v.Y(ry[1])); ctx.stroke(); });
    var rr = Math.max(5, 0.35 * v.s);
    ctx.fillStyle = col.orange; ctx.strokeStyle = col.ink; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.arc(v.X(robot.x), v.Y(robot.y), rr, 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(v.X(robot.x), v.Y(robot.y)); ctx.lineTo(v.X(robot.x) + 1.4 * rr * Math.cos(robot.th), v.Y(robot.y) - 1.4 * rr * Math.sin(robot.th)); ctx.stroke();
    read.innerHTML = '<span><b>steps</b> ' + steps + '</span><span><b>cells observed</b> ' + Math.round(100 * known / (GW * GH)) + '%</span>' +
      '<span>light = probably free, dark = probably occupied, background = unknown</span>';
  }

  var acc = 0;
  var loop = K.loop(root, function (dt) { acc += dt; while (acc > 0.06) { acc -= 0.06; step(); } draw(); });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { v = K.view(cnv.W, cnv.H, 0, G.W, 0, G.H, 4); draw(); };
  reset();
  cnv.onresize();
  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); }};
}};
})();
