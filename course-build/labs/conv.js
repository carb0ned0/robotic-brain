/* Lab "conv" (Module 11, Lesson 2): convolution explorer.
   Left: a 16 x 16 grey image you can draw on. Right: the feature map from sliding a 3 x 3 kernel
   over it (zero padding of 1, so it stays 16 x 16). Orange = positive response, blue = negative.
   Hover (or tap) an output pixel to see the 3 x 3 window and the nine products that make its value. */
(function () {
'use strict';
var K = window.LABS._kit;
var N = 16;

var KERNELS = {
  blur: ['Box blur (average)', [[1 / 9, 1 / 9, 1 / 9], [1 / 9, 1 / 9, 1 / 9], [1 / 9, 1 / 9, 1 / 9]]],
  sharpen: ['Sharpen', [[0, -1, 0], [-1, 5, -1], [0, -1, 0]]],
  sobelx: ['Sobel x (vertical edges)', [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]],
  sobely: ['Sobel y (horizontal edges)', [[-1, -2, -1], [0, 0, 0], [1, 2, 1]]],
  outline: ['Outline (Laplacian)', [[0, -1, 0], [-1, 4, -1], [0, -1, 0]]],
  corner: ['Top-left corner', [[-1, -1, -1], [-1, 1, 1], [-1, 1, 1]]],
  identity: ['Identity (copy)', [[0, 0, 0], [0, 1, 0], [0, 0, 0]]]
};

function preset(name) {
  var g = [], r, c;
  for (r = 0; r < N; r++) { g.push(new Array(N).fill(0)); }
  var put = function (rr, cc, v) { if (rr >= 0 && rr < N && cc >= 0 && cc < N) g[rr][cc] = v == null ? 1 : v; };
  if (name === 'square') { for (r = 4; r < 12; r++) for (c = 4; c < 12; c++) put(r, c); }
  else if (name === 'outline') { for (r = 3; r < 13; r++) for (c = 3; c < 13; c++) if (r === 3 || r === 12 || c === 3 || c === 12) put(r, c); }
  else if (name === 'plus') { for (r = 2; r < 14; r++) { put(r, 7); put(r, 8); put(7, r); put(8, r); } }
  else if (name === 'diag') { for (r = 1; r < 15; r++) { put(r, r); put(r, r - 1); } }
  else if (name === 'circle') { for (r = 0; r < N; r++) for (c = 0; c < N; c++) { var d = Math.hypot(r - 7.5, c - 7.5); if (d < 5.6) put(r, c); } }
  else if (name === 'robot') {
    for (r = 4; r < 13; r++) for (c = 3; c < 13; c++) put(r, c, 0.75);   // head
    for (r = 6; r < 8; r++) { put(r, 5, 0); put(r, 6, 0); put(r, 9, 0); put(r, 10, 0); }   // eyes
    for (c = 6; c < 10; c++) put(10, c, 0.25);                            // mouth
    put(3, 8, 0.75); put(2, 8, 0.75); put(1, 7, 1); put(1, 8, 1);        // antenna
  }
  else if (name === 'gradient') { for (r = 0; r < N; r++) for (c = 0; c < N; c++) put(r, c, c / (N - 1)); }
  return g;
}

window.LABS.conv = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Convolution explorer', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.5, min: 170, max: 420, label: 'A 16 by 16 image you can draw on, and the feature map a 3 by 3 kernel produces from it'});
  var ctx = cnv.ctx, col = K.colors();
  var S = {kernel: 'sobelx', img: preset('robot'), relu: false, brush: 1};
  var kern = KERNELS.sobelx[1].map(function (r) { return r.slice(); });
  var out = [], hov = null, L = null, paintVal = 1;

  var ctl = K.controls(root);
  var kSel = K.select(ctl, 'Kernel', Object.keys(KERNELS).map(function (k) { return [k, KERNELS[k][0]]; }).concat([['custom', 'Your own numbers']]), S.kernel, function (x) {
    S.kernel = x;
    if (KERNELS[x]) { kern = KERNELS[x][1].map(function (r) { return r.slice(); }); syncInputs(); }
    compute(); draw();
  });
  K.select(ctl, 'Image', [['robot', 'Robot face'], ['square', 'Filled square'], ['outline', 'Square outline'], ['plus', 'Plus sign'], ['diag', 'Diagonal line'], ['circle', 'Disc'], ['gradient', 'Smooth ramp'], ['blank', 'Blank (draw your own)']], 'robot', function (x) {
    S.img = preset(x); compute(); draw();
  });
  K.select(ctl, 'Output', [['raw', 'Raw feature map'], ['relu', 'After ReLU (negatives become 0)']], 'raw', function (x) { S.relu = x === 'relu'; draw(); });
  K.select(ctl, 'Brush', [['1', 'White (1.0)'], ['0.5', 'Grey (0.5)'], ['0', 'Eraser (0)']], '1', function (x) { S.brush = +x; });

  /* nine editable kernel weights */
  var kl = K.el('label', 'kwrap'); kl.appendChild(K.el('span', 'lt', 'Kernel weights'));
  var kg = K.el('div', 'kgrid'); kl.appendChild(kg); ctl.appendChild(kl);
  var inputs = [];
  for (var i = 0; i < 9; i++) {
    (function (i) {
      var inp = document.createElement('input');
      inp.type = 'number'; inp.step = '0.1'; inp.setAttribute('aria-label', 'Kernel row ' + (Math.floor(i / 3) + 1) + ', column ' + (i % 3 + 1));
      inp.addEventListener('input', function () {
        var v = parseFloat(inp.value);
        if (!isFinite(v)) return;
        kern[Math.floor(i / 3)][i % 3] = v;
        S.kernel = 'custom'; kSel.value = 'custom';
        compute(); draw();
      });
      kg.appendChild(inp); inputs.push(inp);
    })(i);
  }
  function syncInputs() { inputs.forEach(function (inp, i) { var v = kern[Math.floor(i / 3)][i % 3]; inp.value = Math.abs(v - 1 / 9) < 1e-9 ? '0.111' : String(v); }); }
  var row = K.row(ctl);
  K.button(row, 'Clear', function () { S.img = preset('blank'); compute(); draw(); });
  K.button(row, 'Invert', function () { S.img = S.img.map(function (r) { return r.map(function (v) { return 1 - v; }); }); compute(); draw(); });
  K.button(row, 'Add noise', function () { var g = K.rng((Date.now() & 0xffff) + 1); S.img = S.img.map(function (r) { return r.map(function (v) { return Math.max(0, Math.min(1, v + g.gauss(0, 0.15))); }); }); compute(); draw(); });
  var read = K.readout(root);

  function px(r, c) { return (r < 0 || r >= N || c < 0 || c >= N) ? 0 : S.img[r][c]; }
  function compute() {
    out = [];
    for (var r = 0; r < N; r++) {
      var o = [];
      for (var c = 0; c < N; c++) {
        var s = 0;
        for (var i = 0; i < 3; i++) for (var j = 0; j < 3; j++) s += kern[i][j] * px(r + i - 1, c + j - 1);
        o.push(s);
      }
      out.push(o);
    }
  }

  function layout() {
    var W = cnv.W, H = cnv.H, gap = Math.max(26, W * 0.07), top = 24;
    var size = Math.min((W - gap - 8) / 2, H - top - 8), cell = size / N;
    var x0 = (W - (2 * size + gap)) / 2;
    L = {cell: cell, size: size, top: top, ax: x0, bx: x0 + size + gap};
  }
  function cellAt(x, y, gx) {
    var c = Math.floor((x - gx) / L.cell), r = Math.floor((y - L.top) / L.cell);
    return (r >= 0 && r < N && c >= 0 && c < N) ? [r, c] : null;
  }

  function mix(a, b, t) { return 'rgb(' + [0, 1, 2].map(function (k) { return Math.round(a[k] + (b[k] - a[k]) * t); }).join(',') + ')'; }
  function draw() {
    if (!L) return;
    var W = cnv.W, H = cnv.H, c = L.cell;
    ctx.clearRect(0, 0, W, H);
    var bg = K.rgb(col.bg), o = K.rgb(col.orange), bl = K.rgb(col.blue);
    /* in a dark theme the "ink" is light, so draw image brightness from black to white in both */
    var black = [12, 11, 10], white = [250, 248, 244];
    var narrow = L.size < 230;
    K.label(ctx, narrow ? 'input (draw)' : 'input image (draw on it)', L.ax, 15, col.muted, {size: 12});
    K.label(ctx, narrow ? 'feature map' : 'feature map: orange +, blue −', L.bx, 15, col.muted, {size: 12});
    for (var r = 0; r < N; r++) for (var q = 0; q < N; q++) {
      ctx.fillStyle = mix(black, white, S.img[r][q]);
      ctx.fillRect(L.ax + q * c, L.top + r * c, c + 0.5, c + 0.5);
    }
    var mx = 1e-9;
    out.forEach(function (rw) { rw.forEach(function (v) { var w = S.relu ? Math.max(0, v) : v; if (Math.abs(w) > mx) mx = Math.abs(w); }); });
    for (r = 0; r < N; r++) for (q = 0; q < N; q++) {
      var v = S.relu ? Math.max(0, out[r][q]) : out[r][q], t = Math.min(1, Math.abs(v) / mx);
      ctx.fillStyle = mix(bg, v >= 0 ? o : bl, t);
      ctx.fillRect(L.bx + q * c, L.top + r * c, c + 0.5, c + 0.5);
    }
    ctx.strokeStyle = col.line2; ctx.lineWidth = 1;
    ctx.strokeRect(L.ax, L.top, L.size, L.size); ctx.strokeRect(L.bx, L.top, L.size, L.size);
    var midY = L.top + L.size / 2, ax1 = L.ax + L.size + 5, ax2 = L.bx - 5;
    if (ax2 - ax1 > 12) K.arrow(ctx, ax1, midY, ax2, midY, col.muted, 1.5, 7);
    if (hov) {
      ctx.strokeStyle = col.orange; ctx.lineWidth = 2;
      ctx.strokeRect(L.ax + (hov[1] - 1) * c, L.top + (hov[0] - 1) * c, 3 * c, 3 * c);
      ctx.strokeRect(L.bx + hov[1] * c, L.top + hov[0] * c, c, c);
    }
    var mn = Infinity, mxv = -Infinity;
    out.forEach(function (rw) { rw.forEach(function (v) { if (v < mn) mn = v; if (v > mxv) mxv = v; }); });
    var html = '<span><b>kernel</b> ' + K.esc(KERNELS[S.kernel] ? KERNELS[S.kernel][0] : 'your own') + '</span>' +
      '<span><b>sum of weights</b> ' + K.fmt(kern.reduce(function (a, rw) { return a + rw[0] + rw[1] + rw[2]; }, 0), 2) + '</span>' +
      '<span><b>output range</b> ' + K.fmt(mn, 2) + ' to ' + K.fmt(mxv, 2) + '</span>';
    if (hov) {
      var terms = [], sum = 0;
      for (var i = 0; i < 3; i++) for (var j = 0; j < 3; j++) {
        var w = kern[i][j], p = px(hov[0] + i - 1, hov[1] + j - 1);
        sum += w * p;
        if (w !== 0) terms.push((terms.length ? (w < 0 ? ' − ' : ' + ') + K.fmt(Math.abs(w), 2) : K.fmt(w, 2)) + '×' + K.fmt(p, 2));
      }
      html += '<span><b>pixel (row ' + hov[0] + ', col ' + hov[1] + ')</b> ' + (terms.length ? terms.join('') : '0') + ' = ' + K.fmt(sum, 2) +
        (S.relu && sum < 0 ? ' → ReLU 0' : '') + '</span>';
    } else {
      html += '<span>Hover over or tap the feature map to see how one value is made.</span>';
    }
    read.innerHTML = html;
  }

  var unDrag = K.drag(cnv.cv, {
    down: function (x, y) {
      var a = cellAt(x, y, L.ax);
      if (a) { paintVal = S.brush; S.img[a[0]][a[1]] = paintVal; compute(); draw(); return true; }
      var b = cellAt(x, y, L.bx);
      hov = b; draw();
      return false;
    },
    move: function (x, y) { var a = cellAt(x, y, L.ax); if (a && S.img[a[0]][a[1]] !== paintVal) { S.img[a[0]][a[1]] = paintVal; compute(); draw(); } },
    hover: function (x, y) {
      var b = cellAt(x, y, L.bx), a = b ? null : cellAt(x, y, L.ax);
      var h = b || a;
      if ((h && hov && h[0] === hov[0] && h[1] === hov[1]) || (!h && !hov)) return;
      hov = h; draw();
    }
  });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { layout(); draw(); };
  syncInputs(); compute(); cnv.onresize();
  return {destroy: function () { unDrag(); cnv.destroy(); unTheme(); }};
}};
})();
