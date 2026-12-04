/* Lab "frames" (Module 2, Lesson 3): a robot frame inside the world frame.
   A point P is fixed in the robot frame; moving or turning the robot changes its world coordinates. */
(function () {
'use strict';
var K = window.LABS._kit;
var D2R = Math.PI / 180;
function wrap(a) { return a - 2 * Math.PI * Math.floor((a + Math.PI) / (2 * Math.PI)); }
function clamp(x, a, b) { return Math.max(a, Math.min(b, x)); }

window.LABS.frames = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Frames and rotation', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.62, min: 260, max: 470, label: 'A robot frame inside the world frame, and a point P that has coordinates in both frames'});
  var ctx = cnv.ctx, col = K.colors(), font = K.css('--body') || 'system-ui, sans-serif', v = null;
  var XMIN = -1.1, XMAX = 8, YMIN = -1.1, YMAX = 5.6;
  var DEF = {x: 4, y: 2, th: 60 * D2R, px: 1.5, py: 0.3};
  var S = {x: DEF.x, y: DEF.y, th: DEF.th, px: DEF.px, py: DEF.py};
  var showSteps = false, hoverMode = null;

  var ctl = K.controls(root);
  var meters = function (x) { return K.fmt(x, 2) + ' m'; };
  var sx = K.slider(ctl, {label: 'Robot x', min: -0.5, max: 7, step: 0.05, value: S.x, fmt: meters}, function (val) { S.x = val; draw(); });
  var sy = K.slider(ctl, {label: 'Robot y', min: -0.5, max: 5, step: 0.05, value: S.y, fmt: meters}, function (val) { S.y = val; draw(); });
  var sth = K.slider(ctl, {label: 'Robot heading θ', min: -180, max: 180, step: 1, value: 60, fmt: function (x) { return Math.round(x) + '°'; }},
    function (val) { S.th = val * D2R; draw(); });
  var spx = K.slider(ctl, {label: 'P, x in the robot frame', min: -2.5, max: 2.5, step: 0.05, value: S.px, fmt: meters}, function (val) { S.px = val; draw(); });
  var spy = K.slider(ctl, {label: 'P, y in the robot frame', min: -2.5, max: 2.5, step: 0.05, value: S.py, fmt: meters}, function (val) { S.py = val; draw(); });
  var row = K.row(ctl);
  var spinBtn = K.button(row, 'Spin the robot', function () {
    if (loop.isRunning()) { loop.stop(); spinBtn.textContent = 'Spin the robot'; }
    else { loop.start(); spinBtn.textContent = 'Stop spinning'; }
  });
  var stepsBtn = K.button(row, 'Show the two steps', function () {
    showSteps = !showSteps;
    stepsBtn.textContent = showSteps ? 'Hide the two steps' : 'Show the two steps';
    draw();
  });
  K.button(row, 'Reset', function () {
    S.x = DEF.x; S.y = DEF.y; S.th = DEF.th; S.px = DEF.px; S.py = DEF.py;
    sync(); draw();
  });
  var read = K.readout(root);

  function sync() {
    sx.set(S.x); sy.set(S.y); sth.set(Math.round(wrap(S.th) / D2R)); spx.set(S.px); spy.set(S.py);
  }
  function toWorld(px, py) {
    var c = Math.cos(S.th), s = Math.sin(S.th);
    return [c * px - s * py + S.x, s * px + c * py + S.y];
  }
  function toRobot(wx, wy) {
    var c = Math.cos(S.th), s = Math.sin(S.th), dx = wx - S.x, dy = wy - S.y;
    return [c * dx + s * dy, -s * dx + c * dy];
  }
  var AX = 1.0;                         /* length of the drawn robot axes, in metres */
  function knob() {                     /* the tip of the x_R arrow doubles as the handle for turning */
    return [v.X(S.x + AX * Math.cos(S.th)), v.Y(S.y + AX * Math.sin(S.th))];
  }

  /* text with a subscript, like x_W */
  function sub(base, s, x, y, color, align) {
    ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left'; ctx.fillStyle = color;
    ctx.font = '700 15px ' + font; var w1 = ctx.measureText(base).width;
    ctx.font = '700 11px ' + font; var w2 = ctx.measureText(s).width;
    var x0 = align === 'center' ? x - (w1 + w2) / 2 : (align === 'right' ? x - w1 - w2 : x);
    ctx.font = '700 15px ' + font; ctx.fillText(base, x0, y);
    ctx.font = '700 11px ' + font; ctx.fillText(s, x0 + w1 + 0.5, y + 4);
  }
  function seg(x1, y1, x2, y2, color, width, dash) {
    ctx.strokeStyle = color; ctx.lineWidth = width; ctx.setLineDash(dash || []);
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.setLineDash([]);
  }

  function draw() {
    var W = cnv.W, H = cnv.H;
    ctx.clearRect(0, 0, W, H);
    K.grid(ctx, v, Math.floor(v.ix(0)), Math.ceil(v.ix(W)), Math.floor(v.iy(H)), Math.ceil(v.iy(0)), 1, col.line);
    var c = Math.cos(S.th), s = Math.sin(S.th);
    var ox = v.X(0), oy = v.Y(0), rx = v.X(S.x), ry = v.Y(S.y);
    var P = toWorld(S.px, S.py), Px = v.X(P[0]), Py = v.Y(P[1]);

    /* world frame */
    K.arrow(ctx, ox, oy, v.X(1.2), oy, col.ink, 2.5);
    K.arrow(ctx, ox, oy, ox, v.Y(1.2), col.ink, 2.5);
    sub('x', 'W', v.X(1.2) + 4, oy - 8, col.ink);
    sub('y', 'W', ox - 8, v.Y(1.2) + 4, col.ink, 'right');
    K.label(ctx, 'world origin', ox - 4, oy + 16, col.muted, {size: 12});

    /* translation t from the world origin to the robot */
    seg(ox, oy, rx, ry, col.muted, 1.5, [6, 5]);
    var tl = Math.hypot(rx - ox, ry - oy) || 1;
    K.label(ctx, 't', (ox + rx) / 2 + 12 * (ry - oy) / tl, (oy + ry) / 2 - 12 * (rx - ox) / tl, col.muted, {size: 15, bold: true, align: 'center'});

    /* the two steps: rotate p_R into world directions, then add t */
    if (showSteps) {
      var qx = c * S.px - s * S.py, qy = s * S.px + c * S.py;
      ctx.setLineDash([5, 4]);
      K.arrow(ctx, ox, oy, v.X(qx), v.Y(qy), col.blue, 2, 9);
      ctx.setLineDash([]);
      seg(v.X(qx), v.Y(qy), Px, Py, col.blue, 1.5, [2, 4]);
      K.label(ctx, '1. rotate: R(θ) p', v.X(qx) + 8, v.Y(qy) + (qy >= 0 ? -12 : 14), col.blue, {size: 13, bold: true});
      /* label the second step a quarter of the way along, on the side away from the robot */
      var sx0 = v.X(qx), sy0 = v.Y(qy), ddx = Px - sx0, ddy = Py - sy0, dl = Math.hypot(ddx, ddy) || 1;
      var nx = ddy / dl, ny = -ddx / dl, lx = sx0 + 0.25 * ddx, ly = sy0 + 0.25 * ddy;
      if (nx * (rx - lx) + ny * (ry - ly) > 0) { nx = -nx; ny = -ny; }
      K.label(ctx, '2. add t', lx + 16 * nx, ly + 16 * ny, col.blue, {size: 13, bold: true, align: 'center'});
    }

    /* heading reference and angle arc */
    seg(rx, ry, rx + 0.95 * v.s, ry, col.muted, 1.2, [4, 4]);
    var ar = Math.max(16, 0.55 * v.s), th = wrap(S.th);
    ctx.strokeStyle = col.ink; ctx.lineWidth = 1.5; ctx.beginPath();
    ctx.arc(rx, ry, ar, 0, -th, th > 0); ctx.stroke();
    K.label(ctx, 'θ', rx + (ar + 11) * Math.cos(-th / 2), ry + (ar + 11) * Math.sin(-th / 2), col.ink, {size: 15, bold: true, align: 'center'});

    /* the robot body */
    var br = 0.3 * v.s;
    ctx.beginPath(); ctx.arc(rx, ry, br, 0, 2 * Math.PI);
    ctx.fillStyle = col.bg; ctx.fill(); ctx.strokeStyle = col.ink; ctx.lineWidth = 2; ctx.stroke();
    ctx.beginPath();                    /* a wedge marking the front */
    ctx.moveTo(rx + br * 0.85 * c, ry - br * 0.85 * s);
    ctx.lineTo(rx + br * 0.35 * Math.cos(S.th + 2.3), ry - br * 0.35 * Math.sin(S.th + 2.3));
    ctx.lineTo(rx + br * 0.35 * Math.cos(S.th - 2.3), ry - br * 0.35 * Math.sin(S.th - 2.3));
    ctx.closePath(); ctx.fillStyle = col.line2; ctx.fill();

    /* robot frame axes */
    var xt = [v.X(S.x + AX * c), v.Y(S.y + AX * s)], yt = [v.X(S.x - AX * s), v.Y(S.y + AX * c)];
    K.arrow(ctx, rx, ry, xt[0], xt[1], col.orange, 3);
    K.arrow(ctx, rx, ry, yt[0], yt[1], col.blue, 3);
    /* x_R label on the side away from y_R; y_R label just past its tip */
    sub('x', 'R', xt[0] + 16 * Math.cos(S.th - 1.2), xt[1] - 16 * Math.sin(S.th - 1.2) + 5, col.orangeD, 'center');
    sub('y', 'R', yt[0] - 16 * s - 6 * c, yt[1] - 16 * c + 6 * s + 5, col.blue, 'center');
    if (hoverMode === 'turn' || mode === 'turn') {
      ctx.strokeStyle = col.orange; ctx.lineWidth = 2; ctx.beginPath();
      ctx.arc(xt[0], xt[1], 13, 0, 2 * Math.PI); ctx.stroke();
    }

    /* the point P: p_R from the robot, p_W from the world origin */
    seg(rx, ry, Px, Py, col.orange, 2, [6, 4]);
    seg(ox, oy, Px, Py, col.ink, 1.5, [6, 4]);
    K.dot(ctx, Px, Py, hoverMode === 'point' ? 10 : 8, col.orange, col.ink);
    K.label(ctx, 'P', Px + 13, Py - 10, col.ink, {size: 16, bold: true});

    var f = function (x) { return K.fmt(x, 2); };
    var qx2 = c * S.px - s * S.py, qy2 = s * S.px + c * S.py;
    read.innerHTML =
      '<span><b>p<sub>R</sub></b> = (' + f(S.px) + ', ' + f(S.py) + ')</span>' +
      '<span><b>R(' + Math.round(th / D2R) + '°)</b> = [' + f(c) + '  ' + f(-s) + ' ; ' + f(s) + '  ' + f(c) + ']</span>' +
      '<span><b>R(θ) p<sub>R</sub></b> = (' + f(qx2) + ', ' + f(qy2) + ')</span>' +
      '<span><b>t</b> = (' + f(S.x) + ', ' + f(S.y) + ')</span>' +
      '<span><b>p<sub>W</sub> = R(θ) p<sub>R</sub> + t</b> = (' + f(P[0]) + ', ' + f(P[1]) + ')</span>';
  }

  var mode = null, grab = [0, 0];
  function hit(px, py) {
    var P = toWorld(S.px, S.py), kb = knob();
    if (Math.hypot(px - v.X(P[0]), py - v.Y(P[1])) < 18) return 'point';
    if (Math.hypot(px - kb[0], py - kb[1]) < 18) return 'turn';
    if (Math.hypot(px - v.X(S.x), py - v.Y(S.y)) < Math.max(20, 0.32 * v.s)) return 'move';
    return null;
  }
  function dragTo(px, py) {
    var wx = v.ix(px), wy = v.iy(py);
    if (mode === 'point') { var p = toRobot(wx, wy); S.px = p[0]; S.py = p[1]; }
    else if (mode === 'turn') { S.th = Math.atan2(wy - S.y, wx - S.x); }
    else if (mode === 'move') { S.x = clamp(wx - grab[0], -0.5, 7); S.y = clamp(wy - grab[1], -0.5, 5); }
    sync(); draw();
  }
  var undrag = K.drag(cnv.cv, {
    down: function (px, py) {
      mode = hit(px, py);
      if (mode === 'turn' && loop.isRunning()) { loop.stop(); spinBtn.textContent = 'Spin the robot'; }
      if (mode === 'move') grab = [v.ix(px) - S.x, v.iy(py) - S.y];
      if (!mode) mode = 'point';        /* tapping empty space puts P there */
      dragTo(px, py);
    },
    move: dragTo,
    up: function () { mode = null; },
    hover: function (px, py) {
      var m = hit(px, py);
      cnv.cv.style.cursor = m === 'move' ? 'move' : (m ? 'grab' : 'crosshair');
      if (m !== hoverMode) { hoverMode = m; draw(); }
    }
  });

  var loop = K.loop(root, function (dt) { S.th = wrap(S.th + 0.7 * dt); sync(); draw(); });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { v = K.view(cnv.W, cnv.H, XMIN, XMAX, YMIN, YMAX, 8); draw(); };
  cnv.onresize();

  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); undrag(); }};
}};
})();
