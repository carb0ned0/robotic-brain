/* Lab "particles" (Module 7, Lesson 1): Monte Carlo localization in a small floor plan.
   The robot follows a loop; its lidar has 12 beams. Particles start spread over the free space. */
(function () {
'use strict';
var K = window.LABS._kit;
var NB = 12, MAXR = 10, SIG = 0.35;

window.LABS.particles = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Particle filter', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.56, min: 230, max: 460, label: 'A floor plan, a robot with lidar beams, and a cloud of particles estimating where it is'});
  var ctx = cnv.ctx, col = K.colors(), rng = K.rng(5), v = null;
  var G = K.GridWorld(K.FLOOR), route = K.FLOOR_ROUTE;
  var S = {n: 500, inject: 'on'};
  var robot, wp, P, W, neff, steps, scan;

  var ctl = K.controls(root);
  K.select(ctl, 'Particles', [['100', 'Fewer particles (100)'], ['500', '500'], ['2000', 'More particles (2000)']], '500', function (x) { S.n = +x; reset(); });
  K.select(ctl, 'Random injection', [['on', 'On (2% each step)'], ['off', 'Off']], 'on', function (x) { S.inject = x; });
  var row = K.row(ctl);
  var runBtn = K.button(row, 'Start', function () {
    if (loop.isRunning()) { loop.stop(); runBtn.textContent = 'Start'; } else { loop.start(); runBtn.textContent = 'Pause'; }
  });
  K.button(row, 'Kidnap the robot', function () {
    var p = randomFree(); robot.x = p[0]; robot.y = p[1]; robot.th = rng.next() * 2 * Math.PI;
    wp = nearestWaypoint(); draw();
  });
  K.button(row, 'Reset', function () { reset(); });
  var read = K.readout(root);

  function randomFree() {
    for (;;) { var x = 1 + rng.next() * (G.W - 2), y = 1 + rng.next() * (G.H - 2); if (!G.occAt(x, y)) return [x, y]; }
  }
  function nearestWaypoint() {
    var best = 0, bd = 1e9;
    route.forEach(function (p, i) { var d = Math.hypot(p[0] - robot.x, p[1] - robot.y); if (d < bd && G.ray(robot.x, robot.y, Math.atan2(p[1] - robot.y, p[0] - robot.x), d + 0.01) >= d) { bd = d; best = i; } });
    return best;
  }
  function reset() {
    robot = {x: route[0][0], y: route[0][1], th: 0}; wp = 1; steps = 0;
    P = []; W = [];
    for (var i = 0; i < S.n; i++) { var p = randomFree(); P.push([p[0], p[1], rng.next() * 2 * Math.PI]); W.push(1 / S.n); }
    neff = S.n; scan = sense(robot.x, robot.y, robot.th, true); draw();
  }
  function sense(x, y, th, noisy) {
    var out = [];
    for (var k = 0; k < NB; k++) {
      var a = th + 2 * Math.PI * k / NB, r = G.ray(x, y, a, MAXR);
      if (noisy && r < MAXR) r = Math.max(0, r + rng.gauss(0, 0.1));
      out.push(r);
    }
    return out;
  }
  function step() {
    /* drive towards the next waypoint */
    var t = route[wp], dx = t[0] - robot.x, dy = t[1] - robot.y, dist = Math.hypot(dx, dy);
    if (dist < 0.3) { wp = (wp + 1) % route.length; return; }
    var want = Math.atan2(dy, dx), err = Math.atan2(Math.sin(want - robot.th), Math.cos(want - robot.th));
    var dth = Math.max(-0.35, Math.min(0.35, err)), d = Math.abs(err) > 0.6 ? 0 : Math.min(0.25, dist);
    /* the real robot moves imperfectly */
    var rd = d * (1 + rng.gauss(0, 0.05)), rth = dth + rng.gauss(0, 0.02);
    var nth = robot.th + rth, nx = robot.x + rd * Math.cos(nth), ny = robot.y + rd * Math.sin(nth);
    if (!G.occAt(nx, ny)) { robot.x = nx; robot.y = ny; }
    robot.th = nth;
    scan = sense(robot.x, robot.y, robot.th, true);
    /* predict: move every particle by the odometry (d, dth), with noise */
    for (var i = 0; i < P.length; i++) {
      var p = P[i], pth = p[2] + dth + rng.gauss(0, 0.05), pd = d * (1 + rng.gauss(0, 0.1)) + rng.gauss(0, 0.02);
      p[2] = pth; p[0] += pd * Math.cos(pth); p[1] += pd * Math.sin(pth);
    }
    /* weight: log-likelihood of the scan, Gaussian + small uniform part per beam */
    var logw = [], mx = -Infinity;
    for (i = 0; i < P.length; i++) {
      p = P[i];
      var lw = 0;
      if (G.occAt(p[0], p[1])) lw = -1e9;
      else for (var k = 0; k < NB; k++) {
        var e = G.ray(p[0], p[1], p[2] + 2 * Math.PI * k / NB, MAXR) - scan[k];
        lw += Math.log(0.95 * Math.exp(-0.5 * e * e / (SIG * SIG)) + 0.05 / MAXR);
      }
      logw.push(lw); if (lw > mx) mx = lw;
    }
    var tot = 0;
    for (i = 0; i < P.length; i++) { W[i] *= Math.exp(logw[i] - mx); tot += W[i]; }
    var s2 = 0;
    for (i = 0; i < P.length; i++) { W[i] /= tot; s2 += W[i] * W[i]; }
    neff = 1 / s2;
    /* resample (low variance) when N_eff < N/2 */
    if (neff < P.length / 2) {
      var NP = [], n = P.length, stepw = 1 / n, ptr = rng.next() * stepw, c = W[0], j = 0;
      for (i = 0; i < n; i++) {
        while (ptr > c && j < n - 1) { j++; c += W[j]; }
        NP.push([P[j][0], P[j][1], P[j][2]]); ptr += stepw;
      }
      if (S.inject === 'on') for (i = 0; i < Math.round(0.02 * n); i++) { var q = randomFree(); NP[Math.floor(rng.next() * n)] = [q[0], q[1], rng.next() * 2 * Math.PI]; }
      P = NP; for (i = 0; i < n; i++) W[i] = 1 / n;
    }
    steps++;
  }
  function estimate() {
    var x = 0, y = 0, cs = 0, sn = 0;
    for (var i = 0; i < P.length; i++) { x += W[i] * P[i][0]; y += W[i] * P[i][1]; cs += W[i] * Math.cos(P[i][2]); sn += W[i] * Math.sin(P[i][2]); }
    var spread = 0;
    for (i = 0; i < P.length; i++) spread += W[i] * ((P[i][0] - x) * (P[i][0] - x) + (P[i][1] - y) * (P[i][1] - y));
    return [x, y, Math.atan2(sn, cs), Math.sqrt(spread)];
  }

  function draw() {
    if (!v) return;
    var W_ = cnv.W, H = cnv.H;
    ctx.clearRect(0, 0, W_, H);
    for (var r = 0; r < G.H; r++) for (var c = 0; c < G.W; c++) if (G.cells[r][c]) {
      ctx.fillStyle = col.ink; ctx.globalAlpha = 0.8; ctx.fillRect(v.X(c), v.Y(r + 1), v.s + 0.5, v.s + 0.5);
    }
    ctx.globalAlpha = 1;
    /* lidar beams */
    ctx.strokeStyle = 'rgba(' + K.rgb(col.orange).join(',') + ',0.35)'; ctx.lineWidth = 1;
    for (var k = 0; k < NB; k++) {
      var a = robot.th + 2 * Math.PI * k / NB;
      ctx.beginPath(); ctx.moveTo(v.X(robot.x), v.Y(robot.y)); ctx.lineTo(v.X(robot.x + scan[k] * Math.cos(a)), v.Y(robot.y + scan[k] * Math.sin(a))); ctx.stroke();
    }
    /* particles */
    ctx.fillStyle = col.blue; ctx.globalAlpha = P.length > 1000 ? 0.35 : 0.55;
    for (var i = 0; i < P.length; i++) ctx.fillRect(v.X(P[i][0]) - 1.5, v.Y(P[i][1]) - 1.5, 3, 3);
    ctx.globalAlpha = 1;
    /* robot */
    var rx = v.X(robot.x), ry = v.Y(robot.y), rr = Math.max(5, 0.35 * v.s);
    ctx.fillStyle = col.orange; ctx.strokeStyle = col.ink; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.arc(rx, ry, rr, 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx + rr * 1.4 * Math.cos(robot.th), ry - rr * 1.4 * Math.sin(robot.th)); ctx.stroke();
    var e = estimate();
    if (e[3] < 2.5) {
      ctx.strokeStyle = col.green; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.arc(v.X(e[0]), v.Y(e[1]), rr + 5, 0, 2 * Math.PI); ctx.stroke();
    }
    var err = Math.hypot(e[0] - robot.x, e[1] - robot.y);
    read.innerHTML = '<span><b>step</b> ' + steps + '</span><span><b>N<sub>eff</sub></b> = ' + Math.round(neff) + ' of ' + P.length + '</span>' +
      '<span><b>cloud spread</b> ' + K.fmt(e[3], 2) + ' m</span>' +
      '<span><b>estimate error</b> ' + (e[3] < 2.5 ? K.fmt(err, 2) + ' m' : '— (not converged)') + '</span>';
  }

  var acc = 0;
  var loop = K.loop(root, function (dt) { acc += dt; while (acc > 0.08) { acc -= 0.08; step(); } draw(); });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { v = K.view(cnv.W, cnv.H, 0, G.W, 0, G.H, 4); draw(); };
  reset();
  cnv.onresize();
  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); }};
}};
})();
