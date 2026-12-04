/* ================= in-app learning environment =================
   Python (Pyodide in a worker), the code editor, runnable lesson code, the playground,
   project workspaces, notes, full backups, installing and offline caching.
   This file is inserted into app.js (same scope) by build.py. */
var SITE = !!window.BRB_SITE && /^https?:$/.test(location.protocol);
var BASE = location.href.replace(/[#?].*$/, '').replace(/[^\/]*$/, '');
var PYCACHE = 'brb-py-' + (D.pyver || 'x');
var coarse = !!(window.matchMedia && matchMedia('(pointer: coarse)').matches);
if (!S.tests) S.tests = {};

/* ---------- small key-value store on IndexedDB (falls back to memory) ---------- */
var DB = (function () {
  var mem = {}, dbp = null, ok = !!window.indexedDB;
  function open() {
    if (!dbp) dbp = new Promise(function (res, rej) {
      try { var r = indexedDB.open('brb', 1); r.onupgradeneeded = function () { r.result.createObjectStore('kv'); }; r.onsuccess = function () { res(r.result); }; r.onerror = function () { rej(r.error); }; }
      catch (e) { rej(e); }
    });
    return dbp;
  }
  function req(mode, fn) {
    return open().then(function (db) {
      return new Promise(function (res, rej) {
        var t = db.transaction('kv', mode), r = fn(t.objectStore('kv'));
        t.oncomplete = function () { res(r ? r.result : undefined); };
        t.onerror = t.onabort = function () { rej(t.error); };
      });
    });
  }
  function fallback(e) { ok = false; return null; }
  return {
    get: function (k) { return ok ? req('readonly', function (s) { return s.get(k); }).catch(function () { ok = false; return mem[k]; }) : Promise.resolve(mem[k]); },
    set: function (k, v) { mem[k] = v; return ok ? req('readwrite', function (s) { return s.put(v, k); }).catch(fallback) : Promise.resolve(); },
    del: function (k) { delete mem[k]; return ok ? req('readwrite', function (s) { return s.delete(k); }).catch(fallback) : Promise.resolve(); },
    prefix: function (p) {
      if (!ok) { var o = {}; Object.keys(mem).forEach(function (k) { if (k.indexOf(p) === 0) o[k] = mem[k]; }); return Promise.resolve(o); }
      return open().then(function (db) {
        return new Promise(function (res, rej) {
          var out = {}, t = db.transaction('kv', 'readonly'), c = t.objectStore('kv').openCursor(IDBKeyRange.bound(p, p + '￿'));
          c.onsuccess = function () { var cur = c.result; if (cur) { out[cur.key] = cur.value; cur.continue(); } };
          t.oncomplete = function () { res(out); }; t.onerror = function () { rej(t.error); };
        });
      }).catch(function () { return {}; });
    },
    clear: function () { mem = {}; return ok ? req('readwrite', function (s) { return s.clear(); }).catch(fallback) : Promise.resolve(); }
  };
})();

/* ---------- downloads ---------- */
function download(name, data, type) {
  var blob = data instanceof Blob ? data : new Blob([data], {type: type || 'text/plain'});
  var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
}
function b64ToBlob(b64, type) { var bin = atob(b64), u = new Uint8Array(bin.length); for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return new Blob([u], {type: type}); }

/* ---------- a persistent banner with an action (updates, install) ---------- */
function banner(msg, label, fn) {
  var b = $('#banner');
  if (!b) { b = document.createElement('div'); b.id = 'banner'; b.className = 'banner'; b.setAttribute('role', 'status'); document.body.appendChild(b); }
  b.innerHTML = '<span>' + esc(msg) + '</span>' + (label ? '<button type="button" class="btn small orange">' + esc(label) + '</button>' : '') + '<button type="button" class="iconbtn" aria-label="Dismiss">✕</button>';
  if (label) $('.btn', b).addEventListener('click', function () { b.remove(); fn(); });
  $('.iconbtn', b).addEventListener('click', function () { b.remove(); });
}

/* ---------- Python client ---------- */
var PY = {w: null, ready: null, seq: 0, pend: {}, info: null, status: ''};
var lessonRan = {};
function pySupported() { return SITE && !!window.Worker; }
function pyNoteHTML() {
  return '<p class="pynote">Running code needs the installed app or the website: <a href="' + esc(D.site) + '" target="_blank" rel="noopener">' + esc(D.site.replace(/^https?:\/\//, '')) + '</a>. In this downloaded file you can still read and copy the code, then run it with Python on a laptop.</p>';
}
function pyStatus(t) { PY.status = t; $$('.pystat').forEach(function (e) { e.textContent = t; e.hidden = !t; }); }
function pyStart() {
  if (PY.ready) return PY.ready;
  if (!pySupported()) return Promise.reject(new Error('Python is not available in this copy'));
  PY.w = new Worker(BASE + 'pyworker.js', {type: 'module'});
  PY.w.onmessage = function (e) {
    var m = e.data, p = PY.pend[m.id];
    if (!p) return;
    if (m.kind === 'out' || m.kind === 'err') { if (p.onOut) p.onOut(m.text, m.kind); }
    else if (m.kind === 'status') pyStatus(m.text);
    else if (m.kind === 'done') { delete PY.pend[m.id]; p.res(m.result); }
    else if (m.kind === 'fail') { delete PY.pend[m.id]; p.rej(new Error(m.error)); }
  };
  PY.w.onerror = function (e) { var msg = (e && e.message) || 'Python stopped unexpectedly'; pyReset(); Object.keys(PY.pend).forEach(function (k) { PY.pend[k].rej(new Error(msg)); }); PY.pend = {}; };
  var t0 = Date.now();
  PY.ready = pyCall('init', {base: BASE}).then(function (info) {
    PY.info = info; pyStatus('');
    offline.check().then(function () { if (offline.state === 'missing') offline.download(); });
    return info;
  }, function (err) {
    pyReset(); pyStatus('');
    if (navigator.onLine === false || /fetch|network|import/i.test(err.message)) err = new Error('Python could not start: it is not saved on this device yet and there is no connection. Connect once, then open Settings and press “Save Python now”.');
    throw err;
  });
  pyStatus('Starting Python…');
  return PY.ready;
}
function pyCall(op, msg, onOut) {
  var id = ++PY.seq; msg.op = op; msg.id = id;
  return new Promise(function (res, rej) { PY.pend[id] = {res: res, rej: rej, onOut: onOut}; PY.w.postMessage(msg); });
}
function pyRun(op, msg, onOut) { return pyStart().then(function () { return pyCall(op, msg, onOut); }); }
function pyReset() { if (PY.w) PY.w.terminate(); PY.w = null; PY.ready = null; PY.info = null; lessonRan = {}; }
function pyStop() {
  var had = Object.keys(PY.pend).length;
  Object.keys(PY.pend).forEach(function (k) { PY.pend[k].rej(new Error('Stopped')); }); PY.pend = {};
  pyReset(); pyStatus('');
  toast(had ? 'Stopped. Python’s memory was cleared; press Run to start again.' : 'Python restarted with a clean memory.');
}

/* ---------- offline: cache Python in the browser ---------- */
var offline = {state: 'unknown', pct: 0, busy: null};
offline.paint = function () {
  var t = offline.state === 'ready' ? 'Python is saved for offline use ✓' : offline.state === 'downloading' ? 'Saving Python for offline use… ' + offline.pct + '%'
    : offline.state === 'missing' ? 'Python is not saved for offline use yet.' : offline.state === 'error' ? 'Saving Python failed (connection lost?). Try again.' : '';
  $$('.offstat').forEach(function (e) { e.textContent = t; });
  $$('.offbtn').forEach(function (e) { e.hidden = !(offline.state === 'missing' || offline.state === 'error'); });
};
offline.check = function () {
  if (!SITE || !window.caches) { offline.state = 'na'; offline.paint(); return Promise.resolve(); }
  return caches.open(PYCACHE).then(function (c) {
    return Promise.all(D.pyfiles.map(function (f) { return c.match(BASE + 'py/' + f[0]); })).then(function (rs) {
      if (offline.state !== 'downloading') offline.state = rs.every(Boolean) ? 'ready' : 'missing';
      offline.paint();
    });
  }).catch(function () { offline.state = 'na'; offline.paint(); });
};
offline.download = function () {
  if (offline.busy) return offline.busy;
  if (!SITE || !window.caches) return Promise.resolve();
  var total = D.pyfiles.reduce(function (a, f) { return a + f[1]; }, 0), got = 0;
  offline.state = 'downloading'; offline.pct = 0; offline.paint();
  offline.busy = caches.open(PYCACHE).then(function (c) {
    var seq = Promise.resolve();
    D.pyfiles.forEach(function (f) {
      seq = seq.then(function () {
        var url = BASE + 'py/' + f[0];
        return c.match(url).then(function (hit) {
          if (hit) { got += f[1]; return; }
          return fetch(url, {cache: 'no-cache'}).then(function (r) {
            if (!r.ok) throw new Error('HTTP ' + r.status);
            var type = r.headers.get('Content-Type') || '';
            if (!r.body || !r.body.getReader) return r.blob().then(function (b) { got += f[1]; return c.put(url, new Response(b, {headers: {'Content-Type': type}})); });
            var rd = r.body.getReader(), parts = [];
            var pump = function () {
              return rd.read().then(function (x) {
                if (x.done) return c.put(url, new Response(new Blob(parts), {headers: {'Content-Type': type}}));
                parts.push(x.value); got += x.value.length; offline.pct = Math.min(99, Math.round(100 * got / total)); offline.paint();
                return pump();
              });
            };
            return pump();
          });
        });
      });
    });
    return seq;
  }).then(function () {
    offline.state = 'ready'; offline.pct = 100; offline.paint();
    if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(function () {});
  }, function () { offline.state = 'error'; offline.paint(); }).then(function () { offline.busy = null; });
  return offline.busy;
};

/* ---------- service worker, updates and installing ---------- */
var installEvt = null, wantReload = false;
function isStandalone() { return !!((window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone); }
function isIOS() { return /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1); }
if (SITE && 'serviceWorker' in navigator) {
  navigator.serviceWorker.register('sw.js').then(function (reg) {
    var waiting = function (w) { banner('A new version of the course is ready.', 'Update now', function () { wantReload = true; w.postMessage('skip'); }); };
    if (reg.waiting && navigator.serviceWorker.controller) waiting(reg.waiting);
    reg.addEventListener('updatefound', function () {
      var nw = reg.installing; if (!nw) return;
      nw.addEventListener('statechange', function () { if (nw.state === 'installed' && navigator.serviceWorker.controller) waiting(nw); });
    });
    setInterval(function () { reg.update().catch(function () {}); }, 3600 * 1000);
  }).catch(function () { /* no offline support here */ });
  navigator.serviceWorker.addEventListener('controllerchange', function () { if (wantReload) { wantReload = false; location.reload(); } });
}
window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); installEvt = e; paintInstall(); });
window.addEventListener('appinstalled', function () { installEvt = null; paintInstall(); toast('Installed. Saving Python for offline use…'); offline.download(); });
function installHTML() {
  if (isStandalone()) return '<p class="inst-ok">' + ICON.check + 'Installed. You are using the app.</p>';
  if (installEvt) return '<button type="button" class="btn orange instbtn">Install the app</button>';
  if (!SITE) return '<p>Open <a href="' + esc(D.site) + '" target="_blank" rel="noopener">the course website</a> in Chrome, Edge or Safari to install it as an app.</p>';
  if (isIOS()) return '<p>On iPhone or iPad: tap <strong>Share</strong> <span aria-hidden="true">⎋</span>, then <strong>Add to Home Screen</strong>. Open it from the home screen once while online, so Python is saved for offline use.</p>';
  return '<p>Use your browser’s menu: <strong>Install app</strong> (Chrome, Edge) or <strong>Add to Home screen</strong>. If the option is missing, reload the page once.</p>';
}
function paintInstall() {
  $$('.inst').forEach(function (box) {
    box.innerHTML = installHTML();
    var b = $('.instbtn', box);
    if (b) b.addEventListener('click', function () {
      if (!installEvt) return;
      installEvt.prompt();
      installEvt.userChoice.then(function (c) { if (c && c.outcome === 'accepted') { installEvt = null; paintInstall(); } });
    });
  });
}
if (SITE && isStandalone()) { offline.check().then(function () { if (offline.state === 'missing') offline.download(); }); }
function appBoxHTML() {
  return '<section class="appbox"><h2>App and offline use</h2>' +
    '<div class="inst"></div>' +
    (SITE ? '<p class="offline-line"><span class="offstat"></span> <button type="button" class="btn ghost small offbtn" hidden>Save Python now (13 MB)</button></p>' : pyNoteHTML()) +
    '<p class="hint"><span class="storeuse"></span>Course version ' + esc(D.course.version) + ', built ' + esc(D.built) + '.</p></section>';
}
function wireAppBox(root) {
  paintInstall(); offline.check();
  $$('.offbtn', root).forEach(function (b) { b.addEventListener('click', function () { offline.download(); }); });
  if (navigator.storage && navigator.storage.estimate) navigator.storage.estimate().then(function (e) {
    var u = $('.storeuse', root); if (u && e && e.usage) u.textContent = 'Using ' + (e.usage / 1048576).toFixed(1) + ' MB of storage. ';
  }).catch(function () {});
}

/* ---------- editor ---------- */
var KEYS = [['Tab', 'indent'], ['⇤', 'outdent'], [':'], ['('], [')'], ['['], [']'], ['{'], ['}'], ['"'], ["'"], ['='], ['#'], ['_'], ['.'], [','], ['↶', 'undo']];
function makeEditor(host, o) {
  o = o || {};
  var box = document.createElement('div'); box.className = 'ed-cm'; host.appendChild(box);
  var ed;
  if (window.CM) ed = window.CM.create(box, {doc: o.doc, onChange: o.onChange, onRun: o.onRun, onSave: o.onSave, readOnly: o.readOnly, wrap: prefVal('wrap') === 'on', label: o.label});
  else {
    var ta = document.createElement('textarea'); ta.className = 'ed-ta'; ta.value = o.doc || ''; ta.spellcheck = false; ta.readOnly = !!o.readOnly; box.appendChild(ta);
    ta.addEventListener('input', function () { if (o.onChange) o.onChange(ta.value); });
    ta.addEventListener('keydown', function (e) { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && o.onRun) { e.preventDefault(); o.onRun(); } else if (e.key === 'Tab') { e.preventDefault(); document.execCommand('insertText', false, '    '); } });
    ed = {get: function () { return ta.value; }, set: function (t) { ta.value = t; }, focus: function () { ta.focus(); }, insert: function (t) { ta.focus(); document.execCommand('insertText', false, t); },
      indent: function () { ed.insert('    '); }, outdent: function () {}, undo: function () { document.execCommand('undo'); }, setReadOnly: function (v) { ta.readOnly = v; }, destroy: function () {}};
  }
  if (coarse && !o.readOnly) {
    var bar = document.createElement('div'); bar.className = 'keybar'; bar.setAttribute('aria-label', 'Extra keys');
    bar.innerHTML = KEYS.map(function (k) { return '<button type="button" data-k="' + esc(k[0]) + '"' + (k[1] ? ' data-a="' + k[1] + '"' : '') + '>' + esc(k[0]) + '</button>'; }).join('');
    bar.addEventListener('mousedown', function (e) { e.preventDefault(); });
    bar.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var a = b.getAttribute('data-a');
      if (a) ed[a](); else ed.insert(b.getAttribute('data-k'));
    });
    host.appendChild(bar);
  }
  return ed;
}

/* ---------- output console ---------- */
function makeConsole(el) {
  el.classList.add('console'); el.setAttribute('aria-live', 'polite');
  var size = 0;
  return {
    el: el,
    clear: function () { el.innerHTML = ''; size = 0; },
    add: function (text, kind) {
      if (size > 200000) return;
      size += text.length;
      if (size > 200000) text += '\n… output cut off here (over 200 000 characters).\n';
      var last = el.lastChild;
      if (last && last.getAttribute && last.getAttribute('data-k') === kind) last.textContent += text;
      else { var s = document.createElement('span'); s.setAttribute('data-k', kind); s.className = 'c-' + kind; s.textContent = text; el.appendChild(s); }
      el.scrollTop = el.scrollHeight;
    },
    text: function () { return el.textContent; }
  };
}

/* ---------- report viewer (HTML pages written by robolib.plot.save_html) ---------- */
function showReports(reports) {
  if (!reports || !reports.length) return;
  var ov = document.createElement('div'); ov.className = 'search report'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'Report');
  ov.innerHTML = '<div class="search-panel report-panel"><div class="report-head"><div class="rtabs">' +
    reports.map(function (r, i) { return '<button type="button" class="btn small ' + (i ? 'ghost' : '') + '" data-i="' + i + '">' + esc(r.name) + '</button>'; }).join('') +
    '</div><button type="button" class="btn ghost small rdl">Download</button><button type="button" class="btn small rclose">Close</button></div><iframe sandbox="" title="Report"></iframe></div>';
  document.body.appendChild(ov);
  var cur = 0, fr = $('iframe', ov);
  var show = function (i) { cur = i; fr.srcdoc = reports[i].html; $$('.rtabs .btn', ov).forEach(function (b, j) { b.classList.toggle('ghost', j !== i); }); };
  $$('.rtabs .btn', ov).forEach(function (b) { b.addEventListener('click', function () { show(+b.getAttribute('data-i')); }); });
  var close = function () { ov.remove(); document.removeEventListener('keydown', esc1); };
  var esc1 = function (e) { if (e.key === 'Escape') close(); };
  document.addEventListener('keydown', esc1);
  $('.rclose', ov).addEventListener('click', close);
  ov.addEventListener('click', function (e) { if (e.target === ov) close(); });
  $('.rdl', ov).addEventListener('click', function () { download(reports[cur].name, reports[cur].html, 'text/html'); });
  show(0);
}

/* ---------- runnable lesson code ---------- */
function snipHosts(root) {
  return $$('pre.snip', root).map(function (pre) { var par = pre.parentElement; return par && par.tagName === 'DIV' && par.classList.contains('sourceCode') ? par : pre; });
}
function enhanceSnips(root, lid) {
  var hosts = snipHosts(root);
  if (!hosts.length) return;
  var blocks = hosts.map(function (host, i) {
    var pre = host.tagName === 'PRE' ? host : $('pre', host);
    var b = {i: i, host: host, pre: pre, orig: pre.innerText.replace(/\n$/, ''), ed: null, edited: false};
    var nxt = host.nextElementSibling;
    b.book = nxt && (nxt.classList.contains('output') || $('pre.output', nxt)) ? (nxt.classList.contains('output') ? nxt : $('pre.output', nxt)) : null;
    var bar = document.createElement('div'); bar.className = 'snipbar';
    bar.innerHTML = '<button type="button" class="btn small run">▶ Run</button><button type="button" class="btn ghost small edit">Edit</button>' +
      '<button type="button" class="btn ghost small toplay">Open in playground</button><span class="pystat" hidden></span>';
    var out = document.createElement('div'); out.className = 'snipout'; out.hidden = true;
    out.innerHTML = '<div class="snipout-h"><span>Your output</span><span class="match"></span><button type="button" class="linkbtn restart">Restart lesson session</button></div><pre class="cons"></pre>';
    host.parentNode.insertBefore(bar, host.nextSibling);
    bar.parentNode.insertBefore(out, bar.nextSibling);
    b.bar = bar; b.out = out; b.cons = makeConsole($('.cons', out));
    return b;
  });
  var code = function (b) { return b.ed ? b.ed.get() : b.orig; };
  var startEdit = function (b, text) {
    if (b.ed) return;
    b.pre.hidden = true;
    var holder = document.createElement('div'); holder.className = 'ed snip-ed'; b.host.appendChild(holder);
    var t = null;
    b.ed = makeEditor(holder, {doc: text == null ? b.orig : text, onRun: function () { run(b); }, label: 'Edit the code, then press Run',
      onChange: function (v) { clearTimeout(t); t = setTimeout(function () { if (v === b.orig) DB.del('edit:' + lid + ':' + b.i); else DB.set('edit:' + lid + ':' + b.i, v); }, 400); }});
    var eb = $('.edit', b.bar); eb.textContent = 'Reset code';
    var cp = $('.copy', b.host); if (cp) cp.hidden = true;
  };
  var stopEdit = function (b) {
    if (!b.ed) return;
    b.ed.destroy(); b.ed = null; $('.snip-ed', b.host).remove(); b.pre.hidden = false;
    $('.edit', b.bar).textContent = 'Edit'; DB.del('edit:' + lid + ':' + b.i);
    var cp = $('.copy', b.host); if (cp) cp.hidden = false;
  };
  var running = false;
  var runOne = function (b, quiet) {
    b.out.hidden = false; b.cons.clear();
    if (quiet) b.cons.add('(Ran first, because later code needs what this block defines.)\n', 'note');
    var t0 = Date.now();
    return pyRun('run', {code: code(b), session: 'lesson:' + lid, cwd: '/home/pyodide/work/lessons/' + lid, filename: '<block ' + (b.i + 1) + '>'}, function (text, kind) { b.cons.add(text, kind); })
      .then(function (r) {
        (lessonRan[lid] = lessonRan[lid] || {})[b.i] = true;
        if (!b.cons.text()) b.cons.add('(no output)', 'note');
        var m = $('.match', b.out), norm = function (s) { return s.split('\n').map(function (l) { return l.replace(/\s+$/, ''); }).join('\n').trim(); };
        var mine = $$('span', b.cons.el).filter(function (x) { return x.getAttribute('data-k') !== 'note'; }).map(function (x) { return x.textContent; }).join('');
        m.textContent = r.ok && b.book && norm(mine) === norm(b.book.innerText) ? '✓ same as the book' : r.ok ? (r.secs >= 0.05 ? r.secs.toFixed(2) + ' s' : '') : '';
        showReports(r.reports);
        return r;
      });
  };
  var run = function (b) {
    if (!pySupported()) { b.out.hidden = false; b.cons.clear(); b.cons.el.innerHTML = pyNoteHTML(); return; }
    if (running) { toast('Code is already running. Wait, or press Stop in the playground.'); return; }
    running = true;
    var ran = lessonRan[lid] || {}, seq = Promise.resolve();
    blocks.slice(0, b.i).forEach(function (p) { if (!ran[p.i]) seq = seq.then(function () { return runOne(p, true); }); });
    $$('.run', b.bar)[0].disabled = true;
    seq.then(function () { return runOne(b, false); })
      .catch(function (e) { b.out.hidden = false; b.cons.add('\n' + e.message + '\n', 'err'); })
      .then(function () { running = false; $$('.run', b.bar)[0].disabled = false; });
  };
  blocks.forEach(function (b) {
    $('.run', b.bar).addEventListener('click', function () { run(b); });
    $('.edit', b.bar).addEventListener('click', function () { if (b.ed) { stopEdit(b); toast('Code reset to the book version'); } else { startEdit(b); b.ed.focus(); } });
    $('.toplay', b.bar).addEventListener('click', function () {
      var parts = blocks.slice(0, b.i + 1).map(function (p, j) { return (j ? '\n\n# ---- block ' + (j + 1) + ' ----\n' : '') + code(p); });
      var name = lid + '-block' + (b.i + 1) + '.py';
      DB.set('play:' + name, '# From the lesson "' + lessonById[lid].title + '" (blocks 1 to ' + (b.i + 1) + ').\n' + parts.join('')).then(function () {
        DB.set('playcur', name); location.hash = 'play';
      });
    });
    $('.restart', b.out).addEventListener('click', function () {
      if (PY.ready) pyRun('reset', {session: 'lesson:' + lid}).catch(function () {});
      lessonRan[lid] = {}; blocks.forEach(function (x) { x.out.hidden = true; }); toast('Lesson session restarted: variables cleared.');
    });
  });
  DB.prefix('edit:' + lid + ':').then(function (eds) {
    Object.keys(eds).forEach(function (k) { var i = +k.split(':').pop(); if (blocks[i]) startEdit(blocks[i], eds[k]); });
  });
}

/* ---------- project files (projects.json) ---------- */
var projFiles = null;
function loadProjFiles() {
  if (projFiles) return Promise.resolve(projFiles);
  return fetch(BASE + 'projects.json').then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(function (j) { projFiles = j; return j; });
}
function projLayout(dir) {
  var pre = dir + '/', edit = [], read = [], sol = {};
  Object.keys(projFiles).sort().forEach(function (p) {
    if (p.indexOf(pre) !== 0) return;
    var rel = p.slice(pre.length);
    if (rel.indexOf('solution/') === 0) sol[rel.slice(9)] = p;
    else if (/^[^\/]+\.py$/.test(rel) && rel !== 'demo.py') edit.push(rel);
    else if (rel !== 'README.md') read.push(rel);
  });
  return {edit: edit, read: read, sol: sol};
}

/* ---------- playground ---------- */
var PLAY_WELCOME = '"""Your Python playground. Everything runs here, offline.\n\nPress Run (Ctrl+Enter) to run this file. Make more files with New file:\nthey can import each other. Type a line in the box under the output to\ntry things one at a time.\n\nrobolib, the course helper library, is here too:\n    from robolib.plot import Figure, save_html\n"""\nimport math\n\nfor deg in (0, 30, 45, 60, 90):\n    print(f"sin({deg:2d} deg) = {math.sin(math.radians(deg)):.3f}")\n';
function viewPlay() {
  main.innerHTML = '<div class="page wide"><h1>Python playground</h1><p class="lede">Write and run Python right here, offline. Your files are saved on this device.</p>' +
    (pySupported() ? '' : pyNoteHTML()) +
    '<div class="ide"><div class="ide-files"><div class="ftabs" role="tablist" aria-label="Files"></div><div class="ide-fbtns"><button type="button" class="btn ghost small" id="pfNew">New file</button><button type="button" class="btn ghost small" id="pfRen">Rename</button><button type="button" class="btn ghost small" id="pfDel">Delete</button><button type="button" class="btn ghost small" id="pfDl">Download</button></div></div>' +
    '<div class="ide-main"><div class="ed ide-ed" id="pfEd"></div>' +
    '<div class="ide-bar"><button type="button" class="btn orange" id="pfRun">▶ Run</button><button type="button" class="btn ghost" id="pfStop">Stop</button><button type="button" class="btn ghost" id="pfClear">Clear output</button>' +
    '<label class="chk"><input type="checkbox" id="pfInTog"> Program input</label><span class="pystat" hidden></span></div>' +
    '<textarea id="pfIn" class="stdin" hidden placeholder="Lines for input(), one per line" aria-label="Program input"></textarea>' +
    '<pre class="ide-out" id="pfOut"></pre>' +
    '<div class="repl"><span aria-hidden="true">&gt;&gt;&gt;</span><input type="text" id="pfRepl" placeholder="Type a Python line and press Enter" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Python line"></div></div></div></div>';
  setTitle('Python playground'); after('play');
  var cons = makeConsole($('#pfOut')), ed = null, files = {}, cur = null, saveT = null, hist = [], hi = 0;
  var tabs = function () {
    $('.ftabs').innerHTML = Object.keys(files).sort().map(function (n) { return '<button type="button" role="tab" class="ftab' + (n === cur ? ' on' : '') + '" aria-selected="' + (n === cur) + '" data-n="' + esc(n) + '">' + esc(n) + '</button>'; }).join('');
    $$('.ftab').forEach(function (b) { b.addEventListener('click', function () { open(b.getAttribute('data-n')); }); });
  };
  var open = function (n) {
    if (ed && cur) files[cur] = ed.get();
    cur = n; DB.set('playcur', n); tabs();
    if (ed) ed.set(files[n]); else ed = makeEditor($('#pfEd'), {doc: files[n], onRun: runIt, label: 'Python file ' + n, onChange: function (v) { files[cur] = v; clearTimeout(saveT); saveT = setTimeout(function () { DB.set('play:' + cur, v); }, 300); }});
  };
  var payload = function () { if (ed) files[cur] = ed.get(); var o = {}; Object.keys(files).forEach(function (n) { o[n] = files[n]; }); return o; };
  function runIt() {
    if (!pySupported()) return;
    cons.clear(); cons.add('▶ ' + cur + '\n', 'note');
    $('#pfRun').disabled = true;
    pyRun('run', {code: payload()[cur], files: payload(), reset: true, session: 'play', cwd: '/home/pyodide/work/play', filename: cur, stdin: $('#pfInTog').checked ? $('#pfIn').value : ''}, function (t, k) { cons.add(t, k); })
      .then(function (r) { cons.add('\n' + (r.ok ? '✓ finished' : '✗ stopped with an error') + ' in ' + r.secs.toFixed(2) + ' s\n', 'note'); showReports(r.reports); })
      .catch(function (e) { cons.add('\n' + e.message + '\n', 'err'); })
      .then(function () { $('#pfRun').disabled = false; });
  }
  $('#pfRun').addEventListener('click', runIt);
  $('#pfStop').addEventListener('click', pyStop);
  $('#pfClear').addEventListener('click', function () { cons.clear(); });
  $('#pfInTog').addEventListener('change', function () { $('#pfIn').hidden = !this.checked; });
  $('#pfRepl').addEventListener('keydown', function (e) {
    var inp = this;
    if (e.key === 'ArrowUp' && hist.length) { e.preventDefault(); hi = Math.max(0, hi - 1); inp.value = hist[hi] || ''; return; }
    if (e.key === 'ArrowDown' && hist.length) { e.preventDefault(); hi = Math.min(hist.length, hi + 1); inp.value = hist[hi] || ''; return; }
    if (e.key !== 'Enter' || !inp.value.trim() || !pySupported()) return;
    var line = inp.value; hist.push(line); hi = hist.length; inp.value = '';
    cons.add('>>> ' + line + '\n', 'note');
    pyRun('run', {code: line, session: 'play', cwd: '/home/pyodide/work/play', filename: '<line>', mode: 'single', files: payload()}, function (t, k) { cons.add(t, k); }).catch(function (er) { cons.add(er.message + '\n', 'err'); });
  });
  $('#pfNew').addEventListener('click', function () {
    var n = prompt('New file name (ending in .py):', 'helpers.py'); if (!n) return;
    n = n.trim().replace(/[^\w.\-]/g, '_'); if (!/\.py$/.test(n)) n += '.py';
    if (files[n] != null) { open(n); return; }
    files[n] = ''; DB.set('play:' + n, ''); open(n);
  });
  $('#pfRen').addEventListener('click', function () {
    var n = prompt('Rename ' + cur + ' to:', cur); if (!n || n === cur) return;
    n = n.trim().replace(/[^\w.\-]/g, '_'); if (!/\.py$/.test(n)) n += '.py';
    if (files[n] != null) { toast('A file called ' + n + ' already exists'); return; }
    files[n] = ed.get(); delete files[cur]; DB.del('play:' + cur); DB.set('play:' + n, files[n]); cur = null; open(n);
  });
  $('#pfDel').addEventListener('click', function () {
    if (!confirm('Delete ' + cur + '? This cannot be undone.')) return;
    delete files[cur]; DB.del('play:' + cur);
    if (!Object.keys(files).length) { files['main.py'] = PLAY_WELCOME; DB.set('play:main.py', PLAY_WELCOME); }
    cur = null; open(Object.keys(files).sort()[0]);
  });
  $('#pfDl').addEventListener('click', function () { download(cur, ed.get(), 'text/x-python'); });
  Promise.all([DB.prefix('play:'), DB.get('playcur')]).then(function (x) {
    Object.keys(x[0]).forEach(function (k) { files[k.slice(5)] = x[0][k]; });
    if (!Object.keys(files).length) { files['main.py'] = PLAY_WELCOME; DB.set('play:main.py', PLAY_WELCOME); }
    open(files[x[1]] != null ? x[1] : (files['main.py'] != null ? 'main.py' : Object.keys(files).sort()[0]));
  });
}

/* ---------- project workspace ---------- */
function testSummary(pid) { var t = S.tests[pid]; return t ? t.p + ' of ' + t.n + ' tasks pass' : ''; }
function parseTests(text) {
  var tasks = [];
  text.split('\n').forEach(function (l) { var m = l.match(/^\s*\[(PASS|FAIL)\]\s+(.+?)(\s{2,}\(\d+ of \d+ checks pass\))?\s*$/); if (m) tasks.push([m[2], m[1] === 'PASS' ? 1 : 0]); });
  return tasks;
}
function taskListHTML(pid) {
  var t = S.tests[pid];
  if (!t) return '<p class="hint">Run the tests to see which tasks pass.</p>';
  return '<ol class="tasks">' + t.t.map(function (x) { return '<li class="' + (x[1] ? 'ok' : '') + '"><span class="tick' + (x[1] ? ' done' : '') + '"></span>' + esc(x[0]) + '</li>'; }).join('') + '</ol>' +
    '<p class="hint">' + t.p + ' of ' + t.n + ' tasks pass · last run ' + esc(t.at) + '</p>';
}
function viewWorkspace(pid) {
  var p = projById[pid], u = unitById[p.unit];
  main.innerHTML = '<div class="page wide"><p class="crumb"><a href="#projects">Projects</a> · <a href="#' + pid + '">Project ' + pnum(pid) + ': ' + esc(p.title) + '</a></p><h1>Workspace: ' + esc(p.title) + '</h1>' +
    (pySupported() ? '' : pyNoteHTML()) + '<div id="wsBody"><p class="hint">Loading the project files…</p></div></div>';
  setTitle('Workspace: ' + p.title); after(pid);
  if (!pySupported()) { $('#wsBody').innerHTML = '<p>Read the brief on the <a href="#' + pid + '">project page</a>.</p>'; return; }
  Promise.all([loadProjFiles(), DB.prefix('ws:' + pid + '/')]).then(function (x) {
    var lay = projLayout(p.dir), mine = {}, ed = null, cur = null, saveT = null, ro = false;
    Object.keys(x[1]).forEach(function (k) { mine[k.slice(('ws:' + pid + '/').length)] = x[1][k]; });
    Object.keys(mine).forEach(function (f) { if (lay.edit.indexOf(f) < 0) lay.edit.push(f); });
    var orig = function (f) { return projFiles[p.dir + '/' + f]; };
    var textOf = function (f) { return mine[f] != null ? mine[f] : (orig(f) || ''); };
    $('#wsBody').innerHTML = '<div class="ws">' +
      '<aside class="ws-side"><h2>Tasks</h2><div id="wsTasks">' + taskListHTML(pid) + '</div>' +
      '<div class="ws-acts"><button type="button" class="btn orange" id="wsTest">Run tests</button><button type="button" class="btn ghost" id="wsDemo">Run demo</button><button type="button" class="btn ghost" id="wsStop">Stop</button></div>' +
      '<h2>Files</h2><p class="hint">Your code</p><div class="flist" id="wsEdit"></div><p class="hint">Read-only</p><div class="flist" id="wsRead"></div>' +
      '<div class="ws-acts"><button type="button" class="btn ghost small" id="wsSol">Show solution</button><button type="button" class="btn ghost small" id="wsReset">Reset file</button><button type="button" class="btn ghost small" id="wsZip">Download .zip</button><label class="btn ghost small">Upload .py<input type="file" id="wsUp" accept=".py,text/x-python" multiple hidden></label></div>' +
      '<p class="hint"><a href="#' + pid + '">Read the project brief</a> · press Ctrl+Enter in the editor to run the tests.</p></aside>' +
      '<div class="ws-main"><div class="ws-quick"><button type="button" class="btn orange small" data-q="wsTest">Run tests</button><button type="button" class="btn ghost small" data-q="wsDemo">Run demo</button><button type="button" class="btn ghost small" data-q="wsStop">Stop</button><a class="btn ghost small" href="#wsTasks">Tasks and files ↓</a></div><div class="ws-fhead"><strong id="wsName"></strong><span id="wsState" class="hint"></span><span class="pystat" hidden></span></div><div class="ed ide-ed" id="wsEd"></div><pre class="ide-out" id="wsOut"></pre></div></div>';
    var cons = makeConsole($('#wsOut'));
    $$('.ws-quick [data-q]').forEach(function (b) { b.addEventListener('click', function () { $('#' + b.getAttribute('data-q')).click(); }); });
    var list = function () {
      $('#wsEdit').innerHTML = lay.edit.map(function (f) { return '<button type="button" class="fbtn' + (f === cur ? ' on' : '') + '" data-f="' + esc(f) + '">' + esc(f) + (mine[f] != null && mine[f] !== orig(f) ? ' <small>edited</small>' : '') + '</button>'; }).join('');
      $('#wsRead').innerHTML = lay.read.map(function (f) { return '<button type="button" class="fbtn ro' + (f === cur ? ' on' : '') + '" data-f="' + esc(f) + '">' + esc(f) + '</button>'; }).join('');
      $$('.fbtn', $('#wsBody')).forEach(function (b) { b.addEventListener('click', function () { open(b.getAttribute('data-f')); }); });
    };
    var open = function (f, text, readOnly) {
      cur = f; ro = readOnly != null ? readOnly : lay.edit.indexOf(f) < 0;
      var doc = text != null ? text : textOf(f);
      if (!ed) ed = makeEditor($('#wsEd'), {doc: doc, onRun: runTests, label: 'Project file', onChange: function (v) {
        if (ro) return; mine[cur] = v; $('#wsState').textContent = 'saving…'; clearTimeout(saveT);
        var f2 = cur; saveT = setTimeout(function () { (v === orig(f2) ? DB.del('ws:' + pid + '/' + f2) : DB.set('ws:' + pid + '/' + f2, v)).then(function () { $('#wsState').textContent = 'saved'; list(); }); }, 400);
      }});
      else ed.set(doc);
      ed.setReadOnly(ro);
      $('#wsName').textContent = f; $('#wsState').textContent = ro ? 'read-only' : (mine[f] != null && mine[f] !== orig(f) ? 'your version' : 'starter version');
      list();
    };
    var userFiles = function () { var o = {}; Object.keys(mine).forEach(function (f) { o[f] = mine[f]; }); return o; };
    var busy = function (v) { ['#wsTest', '#wsDemo', '#wsZip'].forEach(function (s) { $(s).disabled = v; }); $$('.ws-quick [data-q=wsTest], .ws-quick [data-q=wsDemo]').forEach(function (b) { b.disabled = v; }); };
    function runTests() {
      busy(true); cons.clear();
      pyRun('tests', {dir: p.dir, files: userFiles()}, function (t, k) { cons.add(t, k); })
        .then(function (r) {
          var tasks = parseTests(cons.text());
          if (tasks.length) {
            var pass = tasks.filter(function (t) { return t[1]; }).length, before = S.tests[pid] ? S.tests[pid].p : 0;
            S.tests[pid] = {p: pass, n: tasks.length, at: today(), t: tasks}; touchDay(); save();
            $('#wsTasks').innerHTML = taskListHTML(pid); renderSide(pid);
            if (pass === tasks.length) toast('All ' + pass + ' tasks pass. Brilliant! Try the demo next.');
            else if (pass > before) toast(pass + ' of ' + tasks.length + ' tasks pass now. Keep going!');
          }
        })
        .catch(function (e) { cons.add('\n' + e.message + '\n', 'err'); })
        .then(function () { busy(false); });
    }
    $('#wsTest').addEventListener('click', runTests);
    $('#wsDemo').addEventListener('click', function () {
      busy(true); cons.clear(); cons.add('▶ demo.py\n', 'note');
      pyRun('demo', {dir: p.dir, files: userFiles()}, function (t, k) { cons.add(t, k); })
        .then(function (r) { cons.add('\n' + (r.ok ? '✓ demo finished' : '✗ the demo stopped with an error (often a task that is not done yet)') + ' in ' + r.secs.toFixed(1) + ' s\n', 'note'); showReports(r.reports); })
        .catch(function (e) { cons.add('\n' + e.message + '\n', 'err'); })
        .then(function () { busy(false); });
    });
    $('#wsStop').addEventListener('click', function () { pyStop(); busy(false); });
    $('#wsSol').addEventListener('click', function () {
      var f = lay.edit.indexOf(cur) >= 0 ? cur : lay.edit[0], sp = lay.sol[f];
      if (!sp) { toast('There is no reference solution for ' + f); return; }
      if (!confirm('Show the reference solution for ' + f + '?\n\nTry each task properly first: you learn most from the struggle. Your own code stays saved.')) return;
      open('solution/' + f, projFiles[sp], true);
    });
    $('#wsReset').addEventListener('click', function () {
      if (lay.edit.indexOf(cur) < 0 || orig(cur) == null) { toast('Choose one of your own files first'); return; }
      if (!confirm('Put ' + cur + ' back to the starter version? Your changes to it will be lost.')) return;
      delete mine[cur]; DB.del('ws:' + pid + '/' + cur); open(cur);
    });
    $('#wsZip').addEventListener('click', function () {
      busy(true);
      pyRun('zip', {dir: p.dir, files: userFiles()}).then(function (r) { download(p.dir + '.zip', b64ToBlob(r.b64, 'application/zip')); toast('Saved ' + p.dir + '.zip: unzip it and run python3 projects/check.py ' + pid); })
        .catch(function (e) { toast('Could not make the zip: ' + e.message); }).then(function () { busy(false); });
    });
    $('#wsUp').addEventListener('change', function () {
      var fl = Array.prototype.slice.call(this.files || []); this.value = '';
      fl.forEach(function (file) {
        file.text().then(function (txt) {
          var n = file.name.replace(/[^\w.\-]/g, '_');
          if (mine[n] != null || orig(n) != null) { if (!confirm('Replace your ' + n + ' with the uploaded file?')) return; }
          if (lay.edit.indexOf(n) < 0) lay.edit.push(n);
          mine[n] = txt; DB.set('ws:' + pid + '/' + n, txt).then(function () { open(n); toast('Uploaded ' + n); });
        });
      });
    });
    open(lay.edit[0] || lay.read[0]);
  }).catch(function (e) { $('#wsBody').innerHTML = '<p class="notice">Could not load the project files (' + esc(e.message) + '). Connect once so the app can save them for offline use.</p>'; });
}

/* ---------- notes ---------- */
function viewNotes() {
  var ids = order.filter(function (l) { return S.notes[l.id]; });
  main.innerHTML = '<div class="page"><div class="read"><h1>Your notes</h1><p class="lede">Everything you wrote in the notes box at the end of each lesson.</p>' +
    (ids.length ? '<p><input type="search" id="nq" placeholder="Search your notes" aria-label="Search your notes"></p><p><button type="button" class="btn ghost small" id="nExp">Export as Markdown</button></p>' : '<p class="notice">No notes yet. Each lesson ends with a notes box: questions, insights, things to try.</p>') +
    '<div id="nlist">' + ids.map(function (l) { var u = unitById[l.unit]; return '<section class="note" data-t="' + esc((l.title + ' ' + S.notes[l.id]).toLowerCase()) + '"><h2><a href="#' + l.id + '">' + esc(l.title) + '</a></h2><p class="hint">' + esc(unitLabel(u)) + '</p><div class="ntext">' + esc(S.notes[l.id]) + '</div></section>'; }).join('') + '</div></div></div>';
  setTitle('Notes'); after('notes');
  if (!ids.length) return;
  $('#nq').addEventListener('input', function () { var q = this.value.toLowerCase().trim(); $$('.note').forEach(function (n) { n.hidden = q && n.getAttribute('data-t').indexOf(q) < 0; }); });
  $('#nExp').addEventListener('click', function () {
    download('robot-brain-notes.md', '# My notes: Build a Robot Brain\n\n' + ids.map(function (l) { return '## ' + unitLabel(unitById[l.unit]) + ': ' + l.title + '\n\n' + S.notes[l.id] + '\n'; }).join('\n'), 'text/markdown');
  });
}

/* ---------- full backup file ---------- */
function fullBackupHTML() {
  return '<section class="section"><h2>Full backup file</h2><p>One file with everything: progress, notes, flashcards, settings, and all the code you wrote in project workspaces, the playground and lessons. Keep it somewhere safe, or open it in the app on another device.</p>' +
    '<p><button type="button" class="btn" id="fbDl">Download backup file</button> <label class="btn ghost">Restore from a file<input type="file" id="fbUp" accept=".json,application/json" hidden></label> <span id="fbMsg"></span></p></section>';
}
function wireFullBackup() {
  $('#fbDl').addEventListener('click', function () {
    Promise.all([DB.prefix('ws:'), DB.prefix('play:'), DB.prefix('edit:')]).then(function (x) {
      var files = Object.assign({}, x[0], x[1], x[2]);
      download('robot-brain-backup-' + today() + '.json', JSON.stringify({kind: 'brb-backup', v: 1, at: new Date().toISOString(), progress: S, prefs: P, files: files}, null, 1), 'application/json');
    });
  });
  $('#fbUp').addEventListener('change', function () {
    var f = this.files && this.files[0]; this.value = ''; if (!f) return;
    f.text().then(function (t) {
      var o = JSON.parse(t);
      if (!o || o.kind !== 'brb-backup' || !o.progress) throw new Error('not a Build a Robot Brain backup file');
      if (!confirm('Replace the progress and code in this app with the backup from ' + (o.at || 'the file').slice(0, 10) + '?')) return;
      S = Object.assign(blank(), o.progress); if (!S.tests) S.tests = {}; save();
      P = o.prefs || {}; savePrefs(); applyPrefs();
      return DB.clear().then(function () { return Promise.all(Object.keys(o.files || {}).map(function (k) { return DB.set(k, o.files[k]); })); })
        .then(function () { toast('Backup restored'); viewBackup(); });
    }).catch(function (e) { $('#fbMsg').textContent = 'That file did not work: ' + e.message; });
  });
}
