/* Lab "pid" (Module 5, Lesson 2): tune P, I and D on a mass with friction and a constant load.
   The whole 6-second run is re-simulated on every change; Play animates a cart along the result. */
(function () {
'use strict';
var K = window.LABS._kit;

window.LABS.pid = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'PID tuner', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.72, min: 300, max: 540, label: 'Step response of a PID-controlled cart: position and motor command over six seconds'});
  var ctx = cnv.ctx, col = K.colors();
  var T = 6, DT = 0.005, TSTEP = 0.25, TLOAD = 3.0;
  var G = {kp: 10, ki: 0, kd: 0, load: 'off', noise: '0', limit: '0', aw: 'on'};
  var sim = null, cursor = T;

  var ctl = K.controls(root);
  var f1 = function (x) { return K.fmt(x, 1); };
  K.slider(ctl, {label: 'Kₚ (proportional)', min: 0, max: 60, step: 0.5, value: G.kp, fmt: f1}, function (x) { G.kp = x; update(); });
  K.slider(ctl, {label: 'Kᵢ (integral)', min: 0, max: 60, step: 0.5, value: G.ki, fmt: f1}, function (x) { G.ki = x; update(); });
  K.slider(ctl, {label: 'K_d (derivative)', min: 0, max: 12, step: 0.1, value: G.kd, fmt: f1}, function (x) { G.kd = x; update(); });
  K.select(ctl, 'Load step at 3 s', [['off', 'Off'], ['on', 'On: +1.0']], G.load, function (x) { G.load = x; update(); });
  K.select(ctl, 'Sensor noise', [['0', 'None'], ['0.002', 'Small (2 mm)'], ['0.01', 'Large (1 cm)']], G.noise, function (x) { G.noise = x; update(); });
  K.select(ctl, 'Motor limit', [['0', 'None'], ['10', '±10'], ['3', '±3']], G.limit, function (x) { G.limit = x; update(); });
  K.select(ctl, 'Anti-windup', [['on', 'On'], ['off', 'Off']], G.aw, function (x) { G.aw = x; update(); });
  var row = K.row(ctl);
  var playBtn = K.button(row, 'Play', function () { cursor = 0; loop.start(); });
  K.button(row, 'Classic PID (30, 40, 6)', function () { setGains(30, 40, 6); });
  K.button(row, 'P only', function () { setGains(10, 0, 0); });
  var read = K.readout(root);
  var sliders = ctl.querySelectorAll('input[type=range]');
  function setGains(p, i, d) {
    [p, i, d].forEach(function (val, k) { sliders[k].value = val; sliders[k].dispatchEvent(new Event('input', {bubbles: true})); });
  }

  function simulate() {
    var rng = K.rng(7), noise = +G.noise, lim = +G.limit;
    var pos = 0, vel = 0, integral = 0, prevM = null;
    var t = [], y = [], ym = [], u = [], r = [];
    var n = Math.round(T / DT);
    for (var k = 0; k < n; k++) {
      var time = k * DT, sp = time >= TSTEP ? 1 : 0;
      var meas = pos + (noise ? rng.gauss(0, noise) : 0);
      var e = sp - meas;
      var d = prevM === null ? 0 : -(meas - prevM) / DT;   /* derivative on measurement: no kick when the setpoint jumps */
      prevM = meas;
      var uRaw = G.kp * e + G.ki * (integral + e * DT) + G.kd * d;
      var uOut = lim ? Math.max(-lim, Math.min(lim, uRaw)) : uRaw;
      if (!(G.aw === 'on' && uOut !== uRaw && e * uRaw > 0)) integral += e * DT;
      var load = 0.5 + (G.load === 'on' && time >= TLOAD ? 1.0 : 0);
      var acc = uOut - load - 4.0 * vel;
      if (pos <= 0 && acc < 0 && vel <= 0) { acc = 0; vel = 0; }     /* resting on its end stop */
      vel += acc * DT; pos += vel * DT;
      if (pos < 0) { pos = 0; vel = 0; }
      t.push(time); y.push(pos); ym.push(meas); u.push(uOut); r.push(sp);
    }
    return {t: t, y: y, ym: ym, u: u, r: r};
  }
  function metrics(s) {
    var end = G.load === 'on' ? TLOAD : T, i0 = Math.round(TSTEP / DT), i1 = Math.round(end / DT) - 1;
    var t10 = null, t90 = null, peak = -1e9, settle = TSTEP;
    for (var i = i0; i <= i1; i++) {
      var yv = s.y[i];
      if (t10 === null && yv >= 0.1) t10 = s.t[i];
      if (t90 === null && yv >= 0.9) t90 = s.t[i];
      if (yv > peak) peak = yv;
      if (Math.abs(yv - 1) > 0.02) settle = s.t[i];
    }
    var unstable = !isFinite(peak) || peak > 5;
    return {rise: t10 !== null && t90 !== null ? t90 - t10 : null, over: Math.max(0, peak - 1) * 100,
      settle: settle >= s.t[i1] - DT ? null : settle - TSTEP, sse: 1 - s.y[i1], unstable: unstable};
  }

  function update() { sim = simulate(); cursor = T; draw(); }

  function plot(x0, y0, w, h, series, ymin, ymax, opts) {
    ctx.save();
    ctx.strokeStyle = col.line2; ctx.lineWidth = 1; ctx.strokeRect(x0, y0, w, h);
    var X = function (tt) { return x0 + w * tt / T; }, Y = function (v) { return y0 + h * (ymax - v) / (ymax - ymin); };
    ctx.font = '11px ' + (K.css('--body') || 'system-ui'); ctx.fillStyle = col.muted; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    opts.ticks.forEach(function (v) {
      ctx.strokeStyle = col.line; ctx.beginPath(); ctx.moveTo(x0, Y(v)); ctx.lineTo(x0 + w, Y(v)); ctx.stroke();
      ctx.fillText(K.fmt(v, Math.abs(v) < 10 && v % 1 ? 1 : 0), x0 - 5, Y(v));
    });
    if (opts.band) {
      ctx.fillStyle = 'rgba(' + K.rgb(col.green).join(',') + ',0.12)';
      ctx.fillRect(X(TSTEP), Y(1.02), w - (X(TSTEP) - x0), Y(0.98) - Y(1.02));
    }
    ctx.beginPath(); ctx.rect(x0, y0, w, h); ctx.clip();
    series.forEach(function (sr) {
      ctx.strokeStyle = sr.color; ctx.lineWidth = sr.width || 2; ctx.setLineDash(sr.dash || []);
      ctx.beginPath();
      var step = Math.max(1, Math.floor(sr.v.length / (w * 1.5)));
      for (var i = 0; i < sr.v.length; i += step) {
        var yy = Math.max(y0 - 50, Math.min(y0 + h + 50, Y(sr.v[i])));
        if (i) ctx.lineTo(X(sim.t[i]), yy); else ctx.moveTo(X(sim.t[i]), yy);
      }
      ctx.stroke(); ctx.setLineDash([]);
    });
    if (cursor < T) { ctx.strokeStyle = col.ink; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(cursor), y0); ctx.lineTo(X(cursor), y0 + h); ctx.stroke(); }
    ctx.restore();
    K.label(ctx, opts.title, x0 + 6, y0 + 11, col.ink, {size: 12, bold: true});
    return {X: X, Y: Y};
  }

  function draw() {
    if (!sim) return;
    var W = cnv.W, H = cnv.H, left = 44, right = 12, pw = W - left - right;
    ctx.clearRect(0, 0, W, H);
    /* the cart on its track */
    var trackY = 30, tx0 = left, tw = pw, xs = function (v) { return tx0 + tw * (v + 0.1) / 1.8; };
    var idx = Math.min(sim.y.length - 1, Math.round(cursor / DT));
    ctx.strokeStyle = col.line2; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(tx0, trackY + 12); ctx.lineTo(tx0 + tw, trackY + 12); ctx.stroke();
    var gx = xs(sim.r[idx]);
    ctx.strokeStyle = col.green; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(gx, trackY - 14); ctx.lineTo(gx, trackY + 18); ctx.stroke();
    K.label(ctx, 'setpoint', gx + 5, trackY - 20, col.green, {size: 11});
    var cx = xs(Math.max(-0.1, Math.min(1.7, sim.y[idx])));
    ctx.fillStyle = col.orange; ctx.strokeStyle = col.ink; ctx.lineWidth = 1.5;
    ctx.fillRect(cx - 16, trackY - 4, 32, 14); ctx.strokeRect(cx - 16, trackY - 4, 32, 14);
    K.dot(ctx, cx - 9, trackY + 12, 3.5, col.ink); K.dot(ctx, cx + 9, trackY + 12, 3.5, col.ink);
    K.label(ctx, 't = ' + K.fmt(sim.t[idx], 2) + ' s', tx0 + tw, trackY - 12, col.muted, {size: 11, align: 'right'});
    /* position plot */
    var top = 64, h1 = Math.round((H - top - 34) * 0.66), h2 = H - top - 34 - h1 - 14;
    var series = [{v: sim.r, color: col.green, width: 1.5, dash: [5, 4]}];
    if (+G.noise) series.push({v: sim.ym, color: 'rgba(' + K.rgb(col.blue).join(',') + ',0.35)', width: 1});
    series.push({v: sim.y, color: col.orange, width: 2.4});
    plot(left, top, pw, h1, series, -0.1, 1.7, {ticks: [0, 0.5, 1, 1.5], band: true, title: 'position (green band: within 2%)'});
    if (G.load === 'on') {
      var xl = left + pw * TLOAD / T;
      ctx.strokeStyle = col.red; ctx.setLineDash([3, 3]); ctx.beginPath(); ctx.moveTo(xl, top); ctx.lineTo(xl, top + h1); ctx.stroke(); ctx.setLineDash([]);
      K.label(ctx, 'load +1', xl + 4, top + h1 - 10, col.red, {size: 11});
    }
    /* command plot */
    var umax = 4;
    for (var i = 0; i < sim.u.length; i++) umax = Math.max(umax, Math.min(80, Math.abs(sim.u[i])));
    umax = Math.ceil(umax / 5) * 5;
    plot(left, top + h1 + 14, pw, h2, [{v: sim.u, color: col.blue, width: 1.6}], -umax, umax, {ticks: [-umax, 0, umax], title: 'motor command u'});
    ctx.fillStyle = col.muted; ctx.textAlign = 'center'; ctx.textBaseline = 'top'; ctx.font = '11px ' + (K.css('--body') || 'system-ui');
    for (var s = 0; s <= T; s++) ctx.fillText(s + ' s', left + pw * s / T, H - 18);

    var m = metrics(sim);
    var f = function (x, d, unit) { return x === null ? '—' : K.fmt(x, d) + unit; };
    read.innerHTML = m.unstable ? '<span><b style="color:var(--red)">Unstable or wildly oscillating.</b> Lower the gains.</span>' :
      '<span><b>rise</b> ' + f(m.rise, 2, ' s') + '</span><span><b>overshoot</b> ' + K.fmt(m.over, 1) + '%</span>' +
      '<span><b>settling</b> ' + f(m.settle, 2, ' s') + '</span>' +
      '<span><b>steady-state error</b> ' + K.fmt(m.sse, 3) + (G.load === 'on' ? ' (just before the load step)' : '') + '</span>';
  }

  var loop = K.loop(root, function (dt) {
    cursor += dt;
    if (cursor >= T) { cursor = T; loop.stop(); playBtn.textContent = 'Play'; }
    else playBtn.textContent = 'Playing…';
    draw();
  });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = draw;
  update();
  return {destroy: function () { loop.destroy(); cnv.destroy(); unTheme(); }};
}};
})();
