/* Lab "attention" (Module 12, Lesson 3): an attention viewer.
   Each row is a token (the query) and shows its softmax weights over the tokens it may see (the keys).
   The heads are built by hand to show patterns that trained transformers are known to learn:
   previous token, pronoun -> object, attend to the first token, and induction (copy what followed last time). */
(function () {
'use strict';
var K = window.LABS._kit;

var SENTENCES = [
  'pick up the box then lift it',
  'bring the red crate to dock two and leave it there',
  'red box then blue bin then red box then blue bin',
  'the robot near the shelf saw a parcel and picked it up'
];
var NOUNS = {box: 1, crate: 1, bin: 1, parcel: 1, dock: 0.4, shelf: 0.4, robot: 0.6, battery: 1};
var PRONOUNS = {it: 1, them: 1};

var HEADS = {
  prev: ['Previous token', function (t, i, j) { return j === i - 1 ? 4 : (j === i ? 1 : 0); }],
  obj: ['Pronoun → object', function (t, i, j) {
    if (PRONOUNS[t[i]]) return (NOUNS[t[j]] || 0) * 4 + (j < i ? 0.3 * j / i : 0);
    return j === i ? 3 : 0;
  }],
  first: ['First token (an "attention sink")', function (t, i, j) { return j === 0 ? 3 : (j === i ? 1 : 0); }],
  induct: ['Induction (what followed last time)', function (t, i, j) {
    return (j > 0 && j <= i && t[j - 1] === t[i] && j - 1 < i) ? 4.5 : (j === i ? 1 : 0);
  }],
  avg: ['No preference (plain average)', function () { return 0; }]
};

window.LABS.attention = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Attention viewer', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.72, min: 300, max: 600, label: 'Attention weights: a grid with one row per query token and one column per key token'});
  var ctx = cnv.ctx, col = K.colors();
  var S = {sent: 0, head: 'obj', causal: true, sharp: 1.0, sel: null};
  var ctl = K.controls(root);
  K.select(ctl, 'Sentence', SENTENCES.map(function (s, i) { return [String(i), s]; }), '0', function (x) { S.sent = +x; S.sel = null; draw(); });
  K.select(ctl, 'Head', Object.keys(HEADS).map(function (h) { return [h, HEADS[h][0]]; }), S.head, function (x) { S.head = x; draw(); });
  K.select(ctl, 'Causal mask', [['on', 'On (a language model)'], ['off', 'Off (can see the future)']], 'on', function (x) { S.causal = x === 'on'; draw(); });
  K.slider(ctl, {label: 'Sharpness (1 / temperature)', min: 0.2, max: 3, step: 0.1, value: 1, fmt: function (x) { return K.fmt(x, 1) + '×'; }}, function (x) { S.sharp = x; draw(); });
  var read = K.readout(root);
  var L = null;

  function weights(t) {
    var f = HEADS[S.head][1], W = [];
    for (var i = 0; i < t.length; i++) {
      var n = S.causal ? i + 1 : t.length, sc = [];
      for (var j = 0; j < n; j++) sc.push(f(t, i, j) * S.sharp);
      var m = Math.max.apply(null, sc), e = sc.map(function (v) { return Math.exp(v - m); }), s = e.reduce(function (a, b) { return a + b; }, 0);
      var row = e.map(function (v) { return v / s; });
      while (row.length < t.length) row.push(null);
      W.push(row);
    }
    return W;
  }
  function draw() {
    var t = SENTENCES[S.sent].split(' '), n = t.length, W = cnv.W, H = cnv.H;
    ctx.clearRect(0, 0, W, H);
    ctx.font = '12px system-ui, sans-serif';
    var lab = 0; t.forEach(function (w) { lab = Math.max(lab, ctx.measureText(w).width); });
    var left = lab + 14, top = lab * 0.72 + 26, cell = Math.max(10, Math.min((W - left - 10) / n, (H - top - 10) / n));
    L = {left: left, top: top, cell: cell, n: n};
    var A = weights(t), o = K.rgb(col.orange), bg = K.rgb(col.bg);
    for (var i = 0; i < n; i++) {
      for (var j = 0; j < n; j++) {
        var x = left + j * cell, y = top + i * cell, w = A[i][j];
        if (w === null) { ctx.fillStyle = col.bg2; ctx.fillRect(x, y, cell - 1, cell - 1); continue; }
        var a = Math.pow(w, 0.7);
        ctx.fillStyle = 'rgb(' + [0, 1, 2].map(function (k) { return Math.round(bg[k] + (o[k] - bg[k]) * a); }).join(',') + ')';
        ctx.fillRect(x, y, cell - 1, cell - 1);
        if (cell > 30 && w >= 0.1) K.label(ctx, Math.round(w * 100) + '', x + cell / 2, y + cell / 2 + 4, a > 0.55 ? '#fff' : col.ink, {size: 10, align: 'center'});
      }
      K.label(ctx, t[i], left - 6, top + i * cell + cell / 2 + 4, S.sel === i ? col.orange : col.ink, {size: 12, align: 'right'});
    }
    for (j = 0; j < n; j++) {
      ctx.save(); ctx.translate(left + j * cell + cell / 2 + 3, top - 6); ctx.rotate(-Math.PI / 4);
      ctx.fillStyle = col.muted; ctx.font = '12px system-ui, sans-serif'; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'; ctx.fillText(t[j], 0, 0); ctx.restore();
    }
    if (S.sel !== null) { ctx.strokeStyle = col.orange; ctx.lineWidth = 2; ctx.strokeRect(left - 1, top + S.sel * cell - 1, n * cell + 1, cell + 1); }
    var html = '<span><b>head</b> ' + K.esc(HEADS[S.head][0]) + '</span><span><b>rows</b> queries (the token doing the looking)</span><span><b>columns</b> keys</span>';
    if (S.sel !== null) {
      var r = A[S.sel].map(function (w, j) { return [w || 0, j]; }).sort(function (a, b) { return b[0] - a[0]; }).slice(0, 3);
      html += '<span><b>“' + K.esc(t[S.sel]) + '” looks at</b> ' + r.map(function (p) { return K.esc(t[p[1]]) + ' ' + Math.round(p[0] * 100) + '%'; }).join(', ') + '</span>';
    } else html += '<span>Tap a row to see where that token looks.</span>';
    if (!S.causal) html += '<span>Without the mask, tokens can use words that come later: fine for understanding a finished text, but a language model would be cheating.</span>';
    read.innerHTML = html;
  }
  var unDrag = K.drag(cnv.cv, {down: function (x, y) {
    if (!L) return false;
    var i = Math.floor((y - L.top) / L.cell);
    S.sel = (i >= 0 && i < L.n) ? (S.sel === i ? null : i) : null; draw(); return false;
  }, move: function () {}});
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = draw;
  S.sel = SENTENCES[0].split(' ').length - 1;
  draw();
  return {destroy: function () { unDrag(); cnv.destroy(); unTheme(); }};
}};
})();
