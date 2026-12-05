/* Lab "tokens" (Module 12, Lesson 1): byte-pair encoding, one merge at a time, then sampling.
   Part 1: type text, press Merge, and watch pairs fuse into tokens (shown as chips).
   Part 2: next-word probabilities for a fixed prompt, reshaped by temperature and top-k. */
(function () {
'use strict';
var K = window.LABS._kit;

var DEFAULT = 'pick up the red box\nbring the red box to dock 2\npick up the blue crate\nput the blue crate on shelf 3\nbring the green bin to dock 1\ngo to shelf 3 then turn left\n';
var WORDS = [['dock', 2.2], ['shelf', 1.7], ['charger', 0.6], ['door', 0.2], ['exit', -0.3], ['ceiling', -1.6], ['banana', -2.6]];

window.LABS.tokens = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Tokenizer and sampling', 'Interactive lab');

  /* ---------------- part 1: BPE ---------------- */
  var ta = K.el('textarea', 'labtext');
  ta.value = DEFAULT; ta.rows = 6; ta.spellcheck = false; ta.setAttribute('aria-label', 'Training text for the tokenizer');
  root.appendChild(ta);
  var ctl = K.controls(root);
  var row = K.row(ctl);
  var nlGuard = true;
  K.button(row, 'Merge once', function () { mergeOnce(); render(); }, '');
  K.button(row, 'Merge ×10', function () { for (var i = 0; i < 10; i++) if (!mergeOnce()) break; render(); });
  K.button(row, 'Merge until done', function () { var n = 0; while (n++ < 400 && mergeOnce()) {} render(); });
  K.button(row, 'Reset', function () { reset(); render(); });
  K.select(ctl, 'Merges may cross', [['no', 'Never across spaces or lines'], ['yes', 'Anything (raw BPE)']], 'no', function (x) { nlGuard = x === 'no'; reset(); render(); });
  var stats = K.readout(root);
  var chips = K.el('div', 'toks'); root.appendChild(chips);
  var mlist = K.el('div', 'labnote'); root.appendChild(mlist);

  var vocab, ids, merges;
  function reset() {
    var text = ta.value || ' ';
    var chars = Array.from(new Set(Array.from(text))).sort();
    vocab = chars.slice(); ids = Array.from(text).map(function (c) { return chars.indexOf(c); }); merges = [];
  }
  function blocked(s) { return nlGuard && (s.indexOf('\n') >= 0 || (s.length > 1 && / /.test(s.slice(1)))); }
  function mergeOnce() {
    var counts = {}, best = null, bestN = 1;
    for (var i = 0; i + 1 < ids.length; i++) {
      var s = vocab[ids[i]] + vocab[ids[i + 1]];
      if (blocked(s)) continue;
      var key = ids[i] + ',' + ids[i + 1];
      counts[key] = (counts[key] || 0) + 1;
      if (counts[key] > bestN) { bestN = counts[key]; best = key; }   // ties: the pair seen first wins
    }
    if (!best) return false;
    var p = best.split(',').map(Number), nid = vocab.length, out = [];
    for (var j = 0; j < ids.length; j++) {
      if (j + 1 < ids.length && ids[j] === p[0] && ids[j + 1] === p[1]) { out.push(nid); j++; } else out.push(ids[j]);
    }
    vocab.push(vocab[p[0]] + vocab[p[1]]); merges.push([vocab[p[0]], vocab[p[1]], bestN]); ids = out;
    return true;
  }
  var vis = function (s) { return K.esc(s).replace(/ /g, '<span class="sp">␣</span>').replace(/\n/g, '<span class="sp">↵</span>'); };
  function render() {
    var nChars = Array.from(ta.value).length;
    stats.innerHTML = '<span><b>characters</b> ' + nChars + '</span><span><b>tokens</b> ' + ids.length + '</span>' +
      '<span><b>vocabulary</b> ' + vocab.length + '</span><span><b>characters per token</b> ' + K.fmt(nChars / Math.max(1, ids.length), 2) + '</span>' +
      '<span><b>merges</b> ' + merges.length + '</span>';
    var html = '', k = 0;
    ids.forEach(function (id) {
      var s = vocab[id];
      html += '<span class="tk t' + (k++ % 4) + (s.length > 1 ? ' m' : '') + '" title="token ' + id + '">' + vis(s) + '</span>';
      if (s.indexOf('\n') >= 0) html += '<br>';
    });
    chips.innerHTML = html;
    var last = merges.slice(-8).reverse();
    mlist.innerHTML = merges.length ? '<b>Latest merges:</b> ' + last.map(function (m) { return '<code>' + vis(m[0]) + '</code>+<code>' + vis(m[1]) + '</code> (' + m[2] + '×)'; }).join(', ') :
      'Press <b>Merge once</b>: the most frequent pair of neighbouring tokens becomes one new token.';
  }
  ta.addEventListener('input', function () { reset(); render(); });

  /* ---------------- part 2: sampling ---------------- */
  var h2 = K.el('p', 'labsub', '<b>Sampling the next word.</b> Prompt: <i>“bring the red crate to the …”</i>. The bars show the probabilities after temperature and top-k.');
  root.appendChild(h2);
  var cnv = K.canvas(root, {ratio: 0.36, min: 190, max: 280, label: 'Bar chart of next-word probabilities'});
  var ctx = cnv.ctx, col = K.colors();
  var S = {T: 1.0, k: 7};
  var ctl2 = K.controls(root);
  K.slider(ctl2, {label: 'Temperature', min: 0.05, max: 3, step: 0.05, value: S.T, fmt: function (x) { return K.fmt(x, 2); }}, function (x) { S.T = x; draw(); });
  K.slider(ctl2, {label: 'Top-k (keep the k most likely)', min: 1, max: 7, step: 1, value: S.k, fmt: function (x) { return Math.round(x) === 7 ? 'all 7' : String(Math.round(x)); }}, function (x) { S.k = Math.round(x); draw(); });
  var row2 = K.row(ctl2);
  var rng = K.rng(3), drawn = [];
  K.button(row2, 'Sample 20 words', function () { drawn = []; for (var i = 0; i < 20; i++) drawn.push(sample()); draw(); });
  var read2 = K.readout(root);

  function probs() {
    var z = WORDS.map(function (w) { return w[1] / S.T; });
    var order = z.map(function (v, i) { return i; }).sort(function (a, b) { return z[b] - z[a]; }).slice(0, S.k);
    var m = Math.max.apply(null, order.map(function (i) { return z[i]; })), p = WORDS.map(function () { return 0; }), s = 0;
    order.forEach(function (i) { p[i] = Math.exp(z[i] - m); s += p[i]; });
    return p.map(function (v) { return v / s; });
  }
  function sample() { var p = probs(), r = rng.next(), a = 0; for (var i = 0; i < p.length; i++) { a += p[i]; if (a > r) return i; } return 0; }
  function draw() {
    var W = cnv.W, H = cnv.H, p = probs();
    ctx.clearRect(0, 0, W, H);
    var n = WORDS.length, x0 = 10, bw = (W - 20) / n, top = 18, base = H - 30;
    var pmax = Math.max.apply(null, p);
    for (var i = 0; i < n; i++) {
      var h = (base - top) * p[i] / pmax, x = x0 + i * bw;
      ctx.fillStyle = p[i] > 0 ? col.orange : col.line;
      ctx.fillRect(x + bw * 0.14, base - h, bw * 0.72, Math.max(1, h));
      K.label(ctx, WORDS[i][0], x + bw / 2, H - 10, col.ink, {size: 12, align: 'center'});
      K.label(ctx, p[i] > 0 ? Math.round(p[i] * 100) + '%' : 'cut', x + bw / 2, base - h - 5, col.muted, {size: 11, align: 'center'});
    }
    var ent = 0; p.forEach(function (q) { if (q > 0) ent -= q * Math.log(q); });
    read2.innerHTML = '<span><b>logits</b> ' + WORDS.map(function (w) { return w[1]; }).join(', ') + '</span>' +
      '<span><b>entropy</b> ' + K.fmt(ent, 2) + ' nats (perplexity ' + K.fmt(Math.exp(ent), 2) + ')</span>' +
      (drawn.length ? '<span><b>20 samples</b> ' + drawn.map(function (i) { return WORDS[i][0]; }).join(' ') + '</span>' : '<span>Press <b>Sample 20 words</b> to draw from these probabilities.</span>');
  }
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = draw;
  reset(); render(); draw();
  return {destroy: function () { cnv.destroy(); unTheme(); }};
}};
})();
