/* Lab kit: shared helpers for the interactive labs.
   Each lab registers window.LABS[id] = {mount(el, meta) -> {destroy()}}.
   Everything here is plain JavaScript with no dependencies, so it runs offline. */
(function () {
'use strict';
var LABS = window.LABS = window.LABS || {};
var K = LABS._kit = {};

K.css = function (name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); };
K.colors = function () {
  var c = {};
  ['bg', 'bg2', 'ink', 'muted', 'line', 'line2', 'orange', 'orange-d', 'blue', 'green', 'red', 'yellow'].forEach(function (n) { c[n.replace('-d', 'D')] = K.css('--' + n); });
  return c;
};
var probe = document.createElement('canvas').getContext('2d');
K.rgb = function (color) {
  probe.fillStyle = '#000'; probe.fillStyle = color;
  var s = String(probe.fillStyle);
  if (s.charAt(0) === '#') return [parseInt(s.slice(1, 3), 16), parseInt(s.slice(3, 5), 16), parseInt(s.slice(5, 7), 16)];
  var m = s.match(/[\d.]+/g);
  return m ? [+m[0], +m[1], +m[2]] : [0, 0, 0];
};
K.esc = function (s) { return String(s).replace(/[&<>"']/g, function (ch) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[ch]; }); };
K.fmt = function (x, d) {
  var s = (+x).toFixed(d == null ? 2 : d);
  return /^-0(\.0*)?$/.test(s) ? s.slice(1) : s;
};
K.el = function (tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
K.head = function (root, title, sub) {
  var h = K.el('div', 'labhead');
  h.appendChild(K.el('h3', '', K.esc(title)));
  if (sub) h.appendChild(K.el('span', '', K.esc(sub)));
  root.appendChild(h);
  return h;
};

/* A canvas that fills its container's width, keeps an aspect ratio and stays sharp on
   high-density screens. Set o.onresize to redraw after a resize. */
K.canvas = function (root, opts) {
  opts = opts || {};
  var cv = K.el('canvas', 'labcv');
  if (opts.label) { cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', opts.label); }
  root.appendChild(cv);
  var ctx = cv.getContext('2d');
  var o = {cv: cv, ctx: ctx, W: 0, H: 0, onresize: null};
  function fit() {
    var w = Math.max(220, root.clientWidth || 600);
    var h = Math.round(Math.max(opts.min || 240, Math.min(opts.max || 460, w * (opts.ratio || 0.56))));
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.style.height = h + 'px';
    cv.width = Math.round(w * dpr);
    cv.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    o.W = w; o.H = h;
    if (o.onresize) o.onresize();
  }
  var ro = window.ResizeObserver ? new ResizeObserver(function () { if (Math.abs((root.clientWidth || 0) - o.W) > 1) fit(); }) : null;
  if (ro) ro.observe(root);
  fit();
  o.destroy = function () { if (ro) ro.disconnect(); };
  return o;
};

/* World-to-pixel mapping that fits [xmin, xmax] x [ymin, ymax] into W x H with equal scales. */
K.view = function (W, H, xmin, xmax, ymin, ymax, pad) {
  pad = pad == null ? 14 : pad;
  var s = Math.min((W - 2 * pad) / (xmax - xmin), (H - 2 * pad) / (ymax - ymin));
  var ox = (W - s * (xmax - xmin)) / 2 - s * xmin;
  var oy = (H + s * (ymax - ymin)) / 2 + s * ymin;
  return {s: s, X: function (x) { return ox + s * x; }, Y: function (y) { return oy - s * y; },
    ix: function (px) { return (px - ox) / s; }, iy: function (py) { return (oy - py) / s; }};
};
K.grid = function (ctx, v, xmin, xmax, ymin, ymax, step, color) {
  ctx.strokeStyle = color; ctx.lineWidth = 1; ctx.beginPath();
  for (var x = Math.ceil(xmin / step - 1e-9) * step; x <= xmax + 1e-9; x += step) { ctx.moveTo(Math.round(v.X(x)) + 0.5, v.Y(ymin)); ctx.lineTo(Math.round(v.X(x)) + 0.5, v.Y(ymax)); }
  for (var y = Math.ceil(ymin / step - 1e-9) * step; y <= ymax + 1e-9; y += step) { ctx.moveTo(v.X(xmin), Math.round(v.Y(y)) + 0.5); ctx.lineTo(v.X(xmax), Math.round(v.Y(y)) + 0.5); }
  ctx.stroke();
};
K.arrow = function (ctx, x1, y1, x2, y2, color, width, head) {
  head = head || 10;
  var a = Math.atan2(y2 - y1, x2 - x1);
  ctx.strokeStyle = color; ctx.fillStyle = color; ctx.lineWidth = width || 2; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2 - Math.cos(a) * head * 0.7, y2 - Math.sin(a) * head * 0.7); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - head * Math.cos(a - 0.42), y2 - head * Math.sin(a - 0.42));
  ctx.lineTo(x2 - head * Math.cos(a + 0.42), y2 - head * Math.sin(a + 0.42));
  ctx.closePath(); ctx.fill();
};
K.dot = function (ctx, x, y, r, fill, stroke) {
  ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 2; ctx.stroke(); }
};
K.label = function (ctx, s, x, y, color, opts) {
  opts = opts || {};
  ctx.font = (opts.bold ? '700 ' : '') + (opts.size || 13) + 'px ' + (K.css('--body') || 'system-ui, sans-serif');
  ctx.fillStyle = color; ctx.textAlign = opts.align || 'left'; ctx.textBaseline = opts.base || 'middle';
  ctx.fillText(s, x, y);
};

/* Controls */
K.controls = function (root) { var c = K.el('div', 'labctl'); root.appendChild(c); return c; };
K.slider = function (parent, o, oninput) {
  var lab = K.el('label');
  var top = K.el('span', 'lt');
  top.appendChild(document.createTextNode(o.label));
  var v = K.el('span', 'v');
  top.appendChild(v);
  lab.appendChild(top);
  var inp = document.createElement('input');
  inp.type = 'range'; inp.min = o.min; inp.max = o.max; inp.step = o.step || 'any'; inp.value = o.value;
  lab.appendChild(inp);
  parent.appendChild(lab);
  var fmt = o.fmt || function (x) { return K.fmt(x, 2); };
  var show = function () { v.textContent = fmt(+inp.value); };
  inp.addEventListener('input', function () { show(); if (oninput) oninput(+inp.value); });
  show();
  return {input: inp, get: function () { return +inp.value; }, set: function (x) { inp.value = x; show(); }};
};
K.select = function (parent, label, options, value, onchange) {
  var lab = K.el('label');
  lab.appendChild(K.el('span', 'lt', K.esc(label)));
  var s = document.createElement('select');
  options.forEach(function (op) { var o = document.createElement('option'); o.value = op[0]; o.textContent = op[1]; s.appendChild(o); });
  s.value = value;
  s.addEventListener('change', function () { onchange(s.value); });
  lab.appendChild(s);
  parent.appendChild(lab);
  return s;
};
K.row = function (parent) { var r = K.el('div', 'row'); parent.appendChild(r); return r; };
K.button = function (row, label, onclick, cls) {
  var b = K.el('button', 'btn small ' + (cls == null ? 'ghost' : cls), K.esc(label));
  b.type = 'button';
  b.addEventListener('click', onclick);
  row.appendChild(b);
  return b;
};
K.readout = function (root) { var r = K.el('div', 'labread'); root.appendChild(r); return r; };

/* Pointer dragging on a canvas. h.down(x, y) returns false to ignore the press. */
K.drag = function (cv, h) {
  var active = false;
  var pos = function (e) { var r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  var down = function (e) {
    var p = pos(e);
    if (h.down(p[0], p[1]) === false) return;
    active = true;
    try { cv.setPointerCapture(e.pointerId); } catch (x) { /* ignore */ }
    e.preventDefault();
  };
  var move = function (e) { var p = pos(e); if (active) { h.move(p[0], p[1]); e.preventDefault(); } else if (h.hover) h.hover(p[0], p[1]); };
  var up = function () { if (active) { active = false; if (h.up) h.up(); } };
  cv.addEventListener('pointerdown', down);
  cv.addEventListener('pointermove', move);
  cv.addEventListener('pointerup', up);
  cv.addEventListener('pointercancel', up);
  return function () {
    cv.removeEventListener('pointerdown', down); cv.removeEventListener('pointermove', move);
    cv.removeEventListener('pointerup', up); cv.removeEventListener('pointercancel', up);
  };
};

/* An animation loop that runs only while the lab is on screen and the page is visible.
   frame(dt) gets the seconds since the last frame (at most 0.05). */
K.loop = function (root, frame) {
  var raf = null, running = false, visible = true, last = 0, dead = false;
  function tick(t) {
    raf = null;
    if (dead || !running || !visible || document.hidden) { last = 0; return; }
    var dt = last ? Math.min(0.05, (t - last) / 1000) : 1 / 60;
    last = t;
    frame(dt);
    if (running && !dead) raf = requestAnimationFrame(tick);
  }
  function kick() { if (!raf && running && visible && !dead && !document.hidden) raf = requestAnimationFrame(tick); }
  var io = window.IntersectionObserver ? new IntersectionObserver(function (es) { visible = es[es.length - 1].isIntersecting; kick(); }) : null;
  if (io) io.observe(root);
  var onVis = function () { kick(); };
  document.addEventListener('visibilitychange', onVis);
  return {
    start: function () { running = true; kick(); },
    stop: function () { running = false; },
    isRunning: function () { return running; },
    destroy: function () {
      dead = true; running = false;
      if (raf) cancelAnimationFrame(raf);
      if (io) io.disconnect();
      document.removeEventListener('visibilitychange', onVis);
    }
  };
};

/* Seeded random numbers (mulberry32) with Gaussian samples, so labs behave the same every time. */
K.rng = function (seed) {
  var s = seed >>> 0, spare = null;
  function next() {
    s = (s + 0x6D2B79F5) >>> 0;
    var t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  return {
    next: next,
    gauss: function (mu, sigma) {
      if (spare !== null) { var z = spare; spare = null; return mu + sigma * z; }
      var u = 0;
      while (u === 0) u = next();
      var v = next(), r = Math.sqrt(-2 * Math.log(u));
      spare = r * Math.sin(2 * Math.PI * v);
      return mu + sigma * r * Math.cos(2 * Math.PI * v);
    },
    reseed: function (x) { s = x >>> 0; spare = null; }
  };
};

/* Call fn when light/dark mode changes. Returns an unsubscribe function. */
K.onTheme = function (fn) {
  var mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  var h = function () { fn(); };
  if (mq) { if (mq.addEventListener) mq.addEventListener('change', h); else if (mq.addListener) mq.addListener(h); }
  var mo = window.MutationObserver ? new MutationObserver(h) : null;
  if (mo) mo.observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme', 'data-contrast']});
  return function () {
    if (mq) { if (mq.removeEventListener) mq.removeEventListener('change', h); else if (mq.removeListener) mq.removeListener(h); }
    if (mo) mo.disconnect();
  };
};
/* A small grid world shared by the localization, mapping and planning labs.
   rows: strings, first string = top row, '#' = wall. Cell size 1 world unit; row 0 at the bottom. */
K.GridWorld = function (rows) {
  var H = rows.length, W = rows[0].length, cells = [];
  for (var r = 0; r < H; r++) { cells.push([]); for (var c = 0; c < W; c++) cells[r].push(rows[H - 1 - r][c] === '#' ? 1 : 0); }
  var g = {W: W, H: H, cells: cells};
  g.occ = function (c, r) { return c < 0 || r < 0 || c >= W || r >= H || cells[r][c] === 1; };
  g.occAt = function (x, y) { return g.occ(Math.floor(x), Math.floor(y)); };
  /* exact grid traversal: distance from (x, y) along angle a to the first wall, or maxR */
  g.ray = function (x, y, a, maxR) {
    var c = Math.floor(x), r = Math.floor(y);
    if (g.occ(c, r)) return 0;
    var dx = Math.cos(a), dy = Math.sin(a), sc = dx > 0 ? 1 : -1, sr = dy > 0 ? 1 : -1;
    var tc = dx !== 0 ? ((c + (sc > 0 ? 1 : 0)) - x) / dx : Infinity, tr = dy !== 0 ? ((r + (sr > 0 ? 1 : 0)) - y) / dy : Infinity;
    var dc = dx !== 0 ? Math.abs(1 / dx) : Infinity, dr = dy !== 0 ? Math.abs(1 / dy) : Infinity, t = 0;
    for (var i = 0; i < 500; i++) {
      if (tc < tr) { t = tc; tc += dc; c += sc; } else { t = tr; tr += dr; r += sr; }
      if (t >= maxR) return maxR;
      if (g.occ(c, r)) return t;
    }
    return maxR;
  };
  return g;
};
K.FLOOR = [
  '########################',
  '#......#...............#',
  '#......#.......####....#',
  '#..............#..#....#',
  '#......#.......####....#',
  '####.###...............#',
  '#..........#####..######',
  '#..........#...........#',
  '#..##......#...........#',
  '#..##..........##......#',
  '#..........#...##......#',
  '#..........#...........#',
  '########################'];
K.FLOOR_ROUTE = [[2.5, 1.5], [9.5, 1.5], [9.5, 3.5], [13.5, 3.5], [13.5, 5.5], [17.5, 5.5], [17.5, 7.5], [21.5, 7.5], [21.5, 11.5], [9.5, 11.5], [9.5, 9.5], [4.5, 9.5], [4.5, 5.5], [2.5, 5.5], [2.5, 1.5]];
})();
