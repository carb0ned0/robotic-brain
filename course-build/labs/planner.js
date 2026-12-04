/* Lab "planner" (Module 8, Lesson 2): paint obstacles, then race BFS, Dijkstra, A*, weighted A*,
   greedy best-first and RRT on the same grid. Expansions are animated in the order they happen. */
(function () {
'use strict';
var K = window.LABS._kit;
var GW = 32, GH = 18, SQ2 = Math.SQRT2;

window.LABS.planner = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Path planner', 'Interactive lab');
  var cnv = K.canvas(root, {ratio: 0.58, min: 220, max: 470, label: 'A grid map: drag to paint walls, drag the start and goal, and watch planners search for a path'});
  var ctx = cnv.ctx, col = K.colors(), v = null;
  var cells, start = [3, 9], goal = [28, 9];
  var S = {algo: 'astar', w: 2, diag: 'yes'};
  var anim = null;          /* {order, path, tree, shown, cost, label, expanded} */
  var race = null;

  var ctl = K.controls(root);
  K.select(ctl, 'Planner', [['bfs', 'BFS (fewest steps)'], ['dijkstra', 'Dijkstra'], ['astar', 'A* (octile heuristic)'],
    ['wastar', 'Weighted A*'], ['greedy', 'Greedy best-first'], ['rrt', 'RRT (random tree)']], S.algo, function (x) { S.algo = x; run(); });
  K.slider(ctl, {label: 'Weight for weighted A*', min: 1, max: 5, step: 0.5, value: S.w, fmt: function (x) { return '× ' + K.fmt(x, 1); }}, function (x) { S.w = x; if (S.algo === 'wastar') run(); });
  K.select(ctl, 'Diagonal moves', [['yes', 'Allowed (8-connected)'], ['no', 'Not allowed (4-connected)']], S.diag, function (x) { S.diag = x; run(); });
  var row = K.row(ctl);
  K.button(row, 'Run', function () { run(); }, '');
  K.button(row, 'Race all', function () { raceAll(); });
  K.button(row, 'Long wall', function () { preset('wall'); });
  K.button(row, 'Rooms', function () { preset('rooms'); });
  K.button(row, 'Clear walls', function () { preset('empty'); });
  var read = K.readout(root);

  function blank() { var g = []; for (var r = 0; r < GH; r++) { g.push(new Uint8Array(GW)); } return g; }
  function preset(kind) {
    cells = blank();
    if (kind === 'wall') { for (var r = 3; r < GH - 3; r++) cells[r][16] = 1; for (var c = 12; c <= 16; c++) { cells[3][c] = 1; cells[GH - 4][c] = 1; } }
    if (kind === 'rooms') {
      var c2, r2;
      for (r2 = 0; r2 < GH; r2++) { if (r2 !== 4 && r2 !== 13) { cells[r2][10] = 1; } if (r2 !== 9 && r2 !== 10) { cells[r2][21] = 1; } }
      for (c2 = 0; c2 < 10; c2++) if (c2 !== 5) cells[9][c2] = 1;
      for (c2 = 22; c2 < GW; c2++) if (c2 !== 26) cells[5][c2] = 1;
      for (c2 = 13; c2 < 19; c2++) cells[13][c2] = 1;
    }
    cells[start[1]][start[0]] = 0; cells[goal[1]][goal[0]] = 0;
    race = null; run();
  }
  function free(c, r) { return c >= 0 && r >= 0 && c < GW && r < GH && !cells[r][c]; }
  function nbrs(c, r) {
    var out = [], d4 = [[1, 0], [-1, 0], [0, 1], [0, -1]], d8 = [[1, 1], [1, -1], [-1, 1], [-1, -1]];
    d4.forEach(function (d) { if (free(c + d[0], r + d[1])) out.push([c + d[0], r + d[1], 1]); });
    if (S.diag === 'yes') d8.forEach(function (d) { if (free(c + d[0], r + d[1]) && free(c + d[0], r) && free(c, r + d[1])) out.push([c + d[0], r + d[1], SQ2]); });
    return out;
  }
  function octile(c, r) { var dx = Math.abs(c - goal[0]), dy = Math.abs(r - goal[1]); return S.diag === 'yes' ? Math.max(dx, dy) + (SQ2 - 1) * Math.min(dx, dy) : dx + dy; }

  /* a binary heap of [priority, tiebreak, key] */
  function Heap() { this.a = []; }
  Heap.prototype.push = function (x) {
    var a = this.a, i = a.length; a.push(x);
    while (i > 0) { var p = (i - 1) >> 1; if (less(a[p], a[i])) break; var t = a[p]; a[p] = a[i]; a[i] = t; i = p; }
  };
  Heap.prototype.pop = function () {
    var a = this.a, top = a[0], last = a.pop();
    if (a.length) {
      a[0] = last; var i = 0;
      for (;;) { var l = 2 * i + 1, r = l + 1, m = i; if (l < a.length && less(a[l], a[m])) m = l; if (r < a.length && less(a[r], a[m])) m = r; if (m === i) break; var t = a[m]; a[m] = a[i]; a[i] = t; i = m; }
    }
    return top;
  };
  function less(x, y) { return x[0] < y[0] || (x[0] === y[0] && x[1] < y[1]); }

  function gridSearch(kind, w) {
    var key = function (c, r) { return r * GW + c; };
    var sk = key(start[0], start[1]), gk = key(goal[0], goal[1]);
    var g = new Float64Array(GW * GH).fill(Infinity), from = new Int32Array(GW * GH).fill(-1), done = new Uint8Array(GW * GH);
    var order = [];
    g[sk] = 0;
    if (kind === 'bfs') {
      var q = [sk], seen = new Uint8Array(GW * GH); seen[sk] = 1;
      for (var qi = 0; qi < q.length; qi++) {
        var k = q[qi]; order.push(k);
        if (k === gk) break;
        nbrs(k % GW, (k / GW) | 0).filter(function (n) { return n[2] === 1 || S.diag === 'yes'; }).forEach(function (n) {
          var nk = key(n[0], n[1]);
          if (!seen[nk]) { seen[nk] = 1; from[nk] = k; g[nk] = g[k] + n[2]; q.push(nk); }
        });
      }
    } else {
      var h = new Heap(), wg = kind === 'greedy' ? 0 : 1, wh = kind === 'dijkstra' ? 0 : kind === 'wastar' ? w : 1;
      h.push([0, 0, sk]);
      while (h.a.length) {
        var it = h.pop(), k2 = it[2];
        if (done[k2]) continue;
        done[k2] = 1; order.push(k2);
        if (k2 === gk) break;
        nbrs(k2 % GW, (k2 / GW) | 0).forEach(function (n) {
          var nk = key(n[0], n[1]), ng = g[k2] + n[2];
          if (kind === 'greedy' ? (from[nk] === -1 && nk !== sk) : ng < g[nk] - 1e-12) {
            g[nk] = ng; from[nk] = k2;
            h.push([wg * ng + wh * octile(n[0], n[1]), -ng, nk]);
          }
        });
      }
    }
    var path = [];
    if (from[gk] !== -1 || gk === sk) { for (var c = gk; c !== -1; c = from[c]) path.push([c % GW, (c / GW) | 0]); path.reverse(); }
    var cost = 0;
    for (var i = 1; i < path.length; i++) cost += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
    return {order: order, path: path, cost: path.length ? cost : Infinity, expanded: order.length};
  }

  function segFree(a, b) {
    var n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1));
    for (var k = 0; k <= n; k++) { var x = a[0] + (b[0] - a[0]) * k / n, y = a[1] + (b[1] - a[1]) * k / n; if (!free(Math.floor(x), Math.floor(y))) return false; }
    return true;
  }
  function rrt() {
    var rng = K.rng(7), s = [start[0] + 0.5, start[1] + 0.5], gl = [goal[0] + 0.5, goal[1] + 0.5];
    var nodes = [s], parent = [-1], step = 1.0, tree = [];
    for (var it = 0; it < 6000; it++) {
      var q = rng.next() < 0.1 ? gl : [rng.next() * GW, rng.next() * GH], best = 0, bd = Infinity;
      for (var i = 0; i < nodes.length; i++) { var d = (nodes[i][0] - q[0]) * (nodes[i][0] - q[0]) + (nodes[i][1] - q[1]) * (nodes[i][1] - q[1]); if (d < bd) { bd = d; best = i; } }
      bd = Math.sqrt(bd); if (bd < 1e-9) continue;
      var f = Math.min(step, bd) / bd, nw = [nodes[best][0] + f * (q[0] - nodes[best][0]), nodes[best][1] + f * (q[1] - nodes[best][1])];
      if (!segFree(nodes[best], nw)) continue;
      nodes.push(nw); parent.push(best); tree.push([nodes[best], nw]);
      if (Math.hypot(gl[0] - nw[0], gl[1] - nw[1]) <= step && segFree(nw, gl)) {
        nodes.push(gl); parent.push(nodes.length - 2); tree.push([nw, gl]);
        var path = [];
        for (var k = nodes.length - 1; k !== -1; k = parent[k]) path.push(nodes[k]);
        path.reverse();
        var cost = 0;
        for (i = 1; i < path.length; i++) cost += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
        return {tree: tree, path: path, cost: cost, expanded: nodes.length, cont: true};
      }
    }
    return {tree: tree, path: [], cost: Infinity, expanded: nodes.length, cont: true};
  }

  var NAMES = {bfs: 'BFS', dijkstra: 'Dijkstra', astar: 'A*', wastar: 'Weighted A*', greedy: 'Greedy', rrt: 'RRT'};
  function solve(kind) { return kind === 'rrt' ? rrt() : gridSearch(kind, S.w); }
  function run() {
    var res = solve(S.algo);
    anim = res; anim.kind = S.algo; anim.shown = 0;
    loop.start();
  }
  function raceAll() {
    race = ['bfs', 'dijkstra', 'astar', 'wastar', 'greedy', 'rrt'].map(function (k) { var r = solve(k); return [k, r]; });
    run();
  }

  function draw() {
    if (!v) return;
    ctx.clearRect(0, 0, cnv.W, cnv.H);
    var s = v.s;
    ctx.fillStyle = col.bg2; ctx.fillRect(v.X(0), v.Y(GH), GW * s, GH * s);
    var n = anim ? (anim.tree ? anim.tree.length : anim.order.length) : 0, shown = anim ? Math.min(n, Math.floor(anim.shown)) : 0;
    if (anim && !anim.tree) {
      ctx.fillStyle = 'rgba(' + K.rgb(col.blue).join(',') + ',0.28)';
      for (var i = 0; i < shown; i++) { var k = anim.order[i], c = k % GW, r = (k / GW) | 0; ctx.fillRect(v.X(c) + 1, v.Y(r + 1) + 1, s - 2, s - 2); }
      if (shown > 0 && shown < n) { var kk = anim.order[shown - 1]; ctx.fillStyle = col.blue; ctx.fillRect(v.X(kk % GW) + 1, v.Y(((kk / GW) | 0) + 1) + 1, s - 2, s - 2); }
    }
    ctx.fillStyle = col.ink;
    for (var r2 = 0; r2 < GH; r2++) for (var c2 = 0; c2 < GW; c2++) if (cells[r2][c2]) ctx.fillRect(v.X(c2), v.Y(r2 + 1), s + 0.5, s + 0.5);
    K.grid(ctx, v, 0, GW, 0, GH, 1, 'rgba(' + K.rgb(col.ink).join(',') + ',0.07)');
    if (anim && anim.tree) {
      ctx.strokeStyle = 'rgba(' + K.rgb(col.blue).join(',') + ',0.6)'; ctx.lineWidth = 1.2; ctx.beginPath();
      for (i = 0; i < shown; i++) { var e = anim.tree[i]; ctx.moveTo(v.X(e[0][0]), v.Y(e[0][1])); ctx.lineTo(v.X(e[1][0]), v.Y(e[1][1])); }
      ctx.stroke();
    }
    var finished = anim && shown >= n;
    if (finished && anim.path.length) {
      ctx.strokeStyle = col.orange; ctx.lineWidth = Math.max(3, s * 0.25); ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.beginPath();
      anim.path.forEach(function (p, j) {
        var x = anim.tree ? p[0] : p[0] + 0.5, y = anim.tree ? p[1] : p[1] + 0.5;
        if (j) ctx.lineTo(v.X(x), v.Y(y)); else ctx.moveTo(v.X(x), v.Y(y));
      });
      ctx.stroke();
    }
    K.dot(ctx, v.X(start[0] + 0.5), v.Y(start[1] + 0.5), Math.max(5, s * 0.38), col.green, col.ink);
    K.dot(ctx, v.X(goal[0] + 0.5), v.Y(goal[1] + 0.5), Math.max(5, s * 0.38), col.red, col.ink);
    var html = '';
    if (anim) {
      html += '<span><b>' + NAMES[anim.kind] + (anim.kind === 'wastar' ? ' (× ' + K.fmt(S.w, 1) + ')' : '') + '</b></span>';
      html += '<span><b>' + (anim.tree ? 'tree nodes' : 'cells expanded') + '</b> ' + (finished ? anim.expanded : Math.min(shown, anim.expanded)) + '</span>';
      html += '<span><b>path length</b> ' + (finished ? (anim.path.length ? K.fmt(anim.cost, 2) + ' cells' : 'no path') : '…') + '</span>';
    }
    if (race) {
      html += '<span style="flex-basis:100%"><b>Race:</b> ' + race.map(function (x) {
        return NAMES[x[0]] + ' ' + (x[1].path.length ? K.fmt(x[1].cost, 1) : '—') + ' / ' + x[1].expanded;
      }).join(' · ') + ' <small>(path length / ' + 'cells expanded or tree nodes)</small></span>';
    }
    read.innerHTML = html || '<span>Drag to paint walls; drag the green start or red goal.</span>';
  }

  var mode = null;
  var undrag = K.drag(cnv.cv, {
    down: function (px, py) {
      if (!v) return false;
      var c = Math.floor(v.ix(px)), r = Math.floor(v.iy(py));
      if (c < 0 || r < 0 || c >= GW || r >= GH) return false;
      if (c === start[0] && r === start[1]) mode = 'start';
      else if (c === goal[0] && r === goal[1]) mode = 'goal';
      else { mode = cells[r][c] ? 'erase' : 'paint'; cells[r][c] = mode === 'paint' ? 1 : 0; }
      anim = null; race = null; draw();
    },
    move: function (px, py) {
      var c = Math.floor(v.ix(px)), r = Math.floor(v.iy(py));
      if (c < 0 || r < 0 || c >= GW || r >= GH) return;
      if (mode === 'start' || mode === 'goal') {
        if (cells[r][c] || (mode === 'start' && c === goal[0] && r === goal[1]) || (mode === 'goal' && c === start[0] && r === start[1])) return;
        if (mode === 'start') start = [c, r]; else goal = [c, r];
      } else if (!((c === start[0] && r === start[1]) || (c === goal[0] && r === goal[1]))) cells[r][c] = mode === 'paint' ? 1 : 0;
      draw();
    },
    up: function () { if (mode === 'start' || mode === 'goal') run(); mode = null; }
  });

  var loop = K.loop(root, function (dt) {
    if (!anim) { loop.stop(); return; }
    var n = anim.tree ? anim.tree.length : anim.order.length;
    anim.shown += Math.max(4, n / 2.2) * dt;      /* every search animates in about two seconds */
    if (anim.shown >= n) { anim.shown = n; loop.stop(); }
    draw();
  });
  var unTheme = K.onTheme(function () { col = K.colors(); draw(); });
  cnv.onresize = function () { v = K.view(cnv.W, cnv.H, 0, GW, 0, GH, 4); draw(); };
  preset('wall');
  cnv.onresize();
  return {destroy: function () { undrag(); loop.destroy(); cnv.destroy(); unTheme(); }};
}};
})();
