/* Lab "arm" (Module 4, Lesson 3): a planar two-link arm.
   Drag the joint angles (forward kinematics) or click a target and watch damped-least-squares IK move the arm there. */
(function () {
'use strict';
var K = window.LABS._kit;
var D2R = Math.PI / 180;
function wrap(a) { return a - 2 * Math.PI * Math.floor((a + Math.PI) / (2 * Math.PI)); }

window.LABS.arm = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Two-link arm', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.7, min: 270, max: 500, label: 'A two-link robot arm, its reachable workspace and the path its hand has traced'});
  var ctx = cnv.ctx, col = K.colors(), v = null;
  var S = {l1: 0.5, l2: 0.3, t1: 40 * D2R, t2: 60 * D2R};
  var mode = 'joints', target = null, tracing = 0, trail = [], status = '';

  var ctl = K.controls(root);
  var deg = function (x) { return Math.round(x) + '°'; }, m = function (x) { return K.fmt(x, 2) + ' m'; };
  K.select(ctl, 'Mode', [['joints', 'Drag the joints'], ['target', 'Click a target']], mode, function (val) {
    mode = val; target = null; tracing = 0; status = ''; draw();
  });
  var s1 = K.slider(ctl, {label: 'Shoulder θ₁', min: -180, max: 180, step: 1, value: 40, fmt: deg}, function (x) { S.t1 = x * D2R; manual(); });
  var s2 = K.slider(ctl, {label: 'Elbow θ₂', min: -180, max: 180, step: 1, value: 60, fmt: deg}, function (x) { S.t2 = x * D2R; manual(); });
  K.slider(ctl, {label: 'Link 1 length l₁', min: 0.2, max: 0.6, step: 0.01, value: S.l1, fmt: m}, function (x) { S.l1 = x; trail = []; draw(); });
  K.slider(ctl, {label: 'Link 2 length l₂', min: 0.1, max: 0.6, step: 0.01, value: S.l2, fmt: m}, function (x) { S.l2 = x; trail = []; draw(); });
  var row = K.row(ctl);
  K.button(row, 'Elbow: flip solution', function () {
    /* the other analytic solution for the same hand position */
    var h = fk(S.t1, S.t2), t2 = -S.t2;
    var t1 = Math.atan2(h[1], h[0]) - Math.atan2(S.l2 * Math.sin(t2), S.l1 + S.l2 * Math.cos(t2));
    S.t1 = wrap(t1); S.t2 = wrap(t2); target = null; tracing = 0; sync(); addTrail(); draw();
  });
  K.button(row, 'Trace a circle', function () {
    mode = 'target'; ctl.querySelector('select').value = 'target';
    tracing = 0.0001; loop.start();
  });
  K.button(row, 'Clear trail', function () { trail = []; draw(); });
  var read = K.readout(root);

  function fk(t1, t2) {
    return [S.l1 * Math.cos(t1) + S.l2 * Math.cos(t1 + t2), S.l1 * Math.sin(t1) + S.l2 * Math.sin(t1 + t2)];
  }
  function sync() { s1.set(Math.round(wrap(S.t1) / D2R)); s2.set(Math.round(wrap(S.t2) / D2R)); }
  function addTrail() { var h = fk(S.t1, S.t2); trail.push(h); if (trail.length > 600) trail.shift(); }
  function manual() { target = null; tracing = 0; status = ''; addTrail(); draw(); }

  /* one damped-least-squares step towards the target, with the joint change limited to maxStep radians */
  function dlsStep(tx, ty, maxStep) {
    var h = fk(S.t1, S.t2), ex = tx - h[0], ey = ty - h[1];
    var s1_ = Math.sin(S.t1), c1 = Math.cos(S.t1), s12 = Math.sin(S.t1 + S.t2), c12 = Math.cos(S.t1 + S.t2);
    var J = [[-S.l1 * s1_ - S.l2 * s12, -S.l2 * s12], [S.l1 * c1 + S.l2 * c12, S.l2 * c12]];
    var lam2 = 0.05 * 0.05;
    var a = J[0][0] * J[0][0] + J[0][1] * J[0][1] + lam2, b = J[0][0] * J[1][0] + J[0][1] * J[1][1];
    var d = J[1][0] * J[1][0] + J[1][1] * J[1][1] + lam2, det = a * d - b * b;
    var w0 = (d * ex - b * ey) / det, w1 = (-b * ex + a * ey) / det;
    var d1 = J[0][0] * w0 + J[1][0] * w1, d2 = J[0][1] * w0 + J[1][1] * w1;
    var n = Math.hypot(d1, d2);
    if (n > maxStep) { d1 *= maxStep / n; d2 *= maxStep / n; }
    S.t1 = wrap(S.t1 + d1); S.t2 = wrap(S.t2 + d2);
    return Math.hypot(ex, ey);
  }

  var loop = K.loop(root, function (dt) {
    if (tracing) {
      var R = Math.min(0.18, 0.3 * (S.l1 + S.l2 - Math.abs(S.l1 - S.l2))), cx = 0.5 * (S.l1 + S.l2 + Math.abs(S.l1 - S.l2));
      var h0 = fk(S.t1, S.t2), a = tracing > 0.001 ? (tracing - 0.001) * 1.2 : 0;
      var c0 = [cx * Math.cos(0.6), cx * Math.sin(0.6)];
      if (tracing < 0.001) {                     /* first move to the start of the circle, then draw */
        target = [c0[0] + R, c0[1]];
        if (Math.hypot(h0[0] - target[0], h0[1] - target[1]) < 1e-3) { tracing = 0.001; trail = []; }
      } else {
        tracing += dt;
        target = [c0[0] + R * Math.cos(a), c0[1] + R * Math.sin(a)];
        if (a > 2 * Math.PI * 1.01) { tracing = 0; }
      }
    }
    if (!target) { loop.stop(); return; }
    var err = 0;
    for (var i = 0; i < 4; i++) err = dlsStep(target[0], target[1], 2.5 * dt / 4);
    var r = Math.hypot(target[0], target[1]);
    var reach = r <= S.l1 + S.l2 + 1e-9 && r >= Math.abs(S.l1 - S.l2) - 1e-9;
    status = reach ? (err < 1e-3 ? 'reached the target' : 'moving…') : 'out of reach: getting as close as it can';
    addTrail(); sync(); draw();
    if (!tracing && (err < 1e-5 || (!reach && Math.abs(Math.sin(S.t2)) < 0.02))) { loop.stop(); }
  });

  function draw() {
    if (!v) return;
    var W = cnv.W, H = cnv.H;
    ctx.clearRect(0, 0, W, H);
    K.grid(ctx, v, Math.floor(v.ix(0) * 5) / 5, v.ix(W), Math.floor(v.iy(H) * 5) / 5, v.iy(0), 0.2, col.line);
    var ox = v.X(0), oy = v.Y(0);
    /* workspace ring */
    var rOut = (S.l1 + S.l2) * v.s, rIn = Math.abs(S.l1 - S.l2) * v.s, o = K.rgb(col.orange);
    ctx.beginPath(); ctx.arc(ox, oy, rOut, 0, 2 * Math.PI); ctx.arc(ox, oy, rIn, 0, 2 * Math.PI, true);
    ctx.fillStyle = 'rgba(' + o.join(',') + ',0.09)'; ctx.fill('evenodd');
    ctx.strokeStyle = 'rgba(' + o.join(',') + ',0.45)'; ctx.lineWidth = 1; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.arc(ox, oy, rOut, 0, 2 * Math.PI); ctx.stroke();
    if (rIn > 1) { ctx.beginPath(); ctx.arc(ox, oy, rIn, 0, 2 * Math.PI); ctx.stroke(); }
    ctx.setLineDash([]);
    K.label(ctx, 'reach l₁ + l₂', ox + rOut * 0.71 + 6, oy + rOut * 0.71 + 6, col.muted, {size: 12});
    /* trail */
    if (trail.length > 1) {
      ctx.strokeStyle = col.blue; ctx.lineWidth = 2; ctx.beginPath();
      trail.forEach(function (p, i) { var X = v.X(p[0]), Y = v.Y(p[1]); if (i) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); });
      ctx.stroke();
    }
    /* base */
    ctx.fillStyle = col.line2; ctx.fillRect(ox - 22, oy + 8, 44, 10);
    /* the arm */
    var ex = v.X(S.l1 * Math.cos(S.t1)), ey = v.Y(S.l1 * Math.sin(S.t1)), h = fk(S.t1, S.t2), hx = v.X(h[0]), hy = v.Y(h[1]);
    ctx.lineCap = 'round';
    ctx.strokeStyle = col.ink; ctx.lineWidth = 12; ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ex, ey); ctx.lineTo(hx, hy); ctx.stroke();
    ctx.strokeStyle = col.orange; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ex, ey); ctx.stroke();
    ctx.strokeStyle = col.yellow || col.orange; ctx.beginPath(); ctx.moveTo(ex, ey); ctx.lineTo(hx, hy); ctx.stroke();
    K.dot(ctx, ox, oy, 7, col.bg, col.ink); K.dot(ctx, ex, ey, 6, col.bg, col.ink);
    /* gripper */
    var a = S.t1 + S.t2, gx = Math.cos(a), gy = -Math.sin(a), px = -gy, py = gx;
    ctx.strokeStyle = col.ink; ctx.lineWidth = 3; ctx.beginPath();
    ctx.moveTo(hx + 9 * px, hy + 9 * py); ctx.lineTo(hx - 9 * px, hy - 9 * py);
    ctx.moveTo(hx + 9 * px, hy + 9 * py); ctx.lineTo(hx + 9 * px + 9 * gx, hy + 9 * py + 9 * gy);
    ctx.moveTo(hx - 9 * px, hy - 9 * py); ctx.lineTo(hx - 9 * px + 9 * gx, hy - 9 * py + 9 * gy);
    ctx.stroke();
    K.label(ctx, 'θ₁', ox + 26, oy - 12, col.orangeD, {size: 14, bold: true});
    K.label(ctx, 'θ₂', ex + 12, ey - 12, col.ink, {size: 14, bold: true});
    /* target */
    if (target) {
      var tx = v.X(target[0]), ty = v.Y(target[1]);
      ctx.strokeStyle = col.green; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.arc(tx, ty, 9, 0, 2 * Math.PI); ctx.moveTo(tx - 14, ty); ctx.lineTo(tx + 14, ty); ctx.moveTo(tx, ty - 14); ctx.lineTo(tx, ty + 14); ctx.stroke();
    }
    var detJ = S.l1 * S.l2 * Math.sin(S.t2), sing = Math.abs(Math.sin(S.t2)) < 0.06;
    read.innerHTML =
      '<span><b>θ₁</b> = ' + Math.round(wrap(S.t1) / D2R) + '°, <b>θ₂</b> = ' + Math.round(wrap(S.t2) / D2R) + '°</span>' +
      '<span><b>hand</b> = (' + K.fmt(h[0], 3) + ', ' + K.fmt(h[1], 3) + ') m</span>' +
      '<span><b>det J</b> = l₁l₂ sin θ₂ = ' + K.fmt(detJ, 4) + (sing ? ' <b style="color:var(--red)">near a singularity</b>' : '') + '</span>' +
      (status ? '<span>' + K.esc(status) + '</span>' : '') +
      (mode === 'target' && !target ? '<span>Click or drag anywhere to set a target.</span>' : '');
  }

  var undrag = K.drag(cnv.cv, {
    down: function (px, py) {
      if (mode !== 'target') {
        /* in joints mode, dragging the hand turns the elbow and shoulder via IK too */
        var h = fk(S.t1, S.t2);
        if (Math.hypot(px - v.X(h[0]), py - v.Y(h[1])) > 22) return false;
      }
      tracing = 0; target = [v.ix(px), v.iy(py)]; loop.start(); draw();
    },
    move: function (px, py) { target = [v.ix(px), v.iy(py)]; loop.start(); },
    up: function () {},
    hover: function (px, py) {
      var h = fk(S.t1, S.t2), near = Math.hypot(px - v.X(h[0]), py - v.Y(h[1])) < 22;
      cnv.cv.style.cursor = mode === 'target' ? 'crosshair' : (near ? 'grab' : 'default');
    }
  });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { v = K.view(cnv.W, cnv.H, -1.25, 1.25, -0.75, 1.25, 10); draw(); };
  cnv.onresize();
  addTrail();
  draw();

  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); undrag(); }};
}};
})();
