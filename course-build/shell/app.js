(function () {
'use strict';
var D = JSON.parse(document.getElementById('data').textContent);
var $ = function (s, el) { return (el || document).querySelector(s); };
var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };
var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); };
var main = $('#main'), side = $('#side'), scrim = $('#scrim');

/* ---------------- indexes ---------------- */
var unitById = {}, lessonById = {}, order = [], partById = {}, labById = {}, projById = {};
D.parts.forEach(function (p) { partById[p.id] = p; });
D.units.forEach(function (u) {
  unitById[u.id] = u;
  u.lessons.forEach(function (l, i) { l.unit = u.id; l.idx = i; l.avail = !!D.avail[l.id]; lessonById[l.id] = l; order.push(l); });
});
D.labs.forEach(function (l) { labById[l.id] = l; });
D.projects.forEach(function (p) { projById[p.id] = p; });
var labsReady = {}; D.labsReady.forEach(function (x) { labsReady[x] = true; });
var projReady = {}; D.projReady.forEach(function (x) { projReady[x] = true; });
var cardsById = {}; D.cards.forEach(function (c) { cardsById[c.id] = c; });
var TOTAL = order.length;
function unitLabel(u) { return u.id === 'cap' ? 'Capstone' : u.id === 'car' ? 'Career' : 'Module ' + u.num; }
function pnum(id) { return String(parseInt(id.slice(1), 10)); }
function unitName(u) { return u.id === 'cap' || u.id === 'car' ? u.title.replace(/^Capstone: /, '') : u.title; }

/* ---------------- storage ---------------- */
var KEY = 'brb.v1', storeOK = true;
function blank() { return {v: 1, done: {}, quiz: {}, cards: {}, notes: {}, tests: {}, last: null, start: null, days: []}; }
var S = blank();
try { var raw = localStorage.getItem(KEY); if (raw) S = Object.assign(blank(), JSON.parse(raw)); } catch (e) { storeOK = false; }
function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { storeOK = false; } }
function pad(n) { return String(n).padStart(2, '0'); }
function dstr(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
function today() { return dstr(new Date()); }
function addDays(ds, n) { var p = ds.split('-').map(Number); return dstr(new Date(p[0], p[1] - 1, p[2] + n)); }
function dayDiff(a, b) { var pa = a.split('-').map(Number), pb = b.split('-').map(Number); return Math.round((new Date(pb[0], pb[1] - 1, pb[2]) - new Date(pa[0], pa[1] - 1, pa[2])) / 864e5); }
function touchDay() { var t = today(); if (!S.start) S.start = t; if (S.days[S.days.length - 1] !== t) { S.days.push(t); if (S.days.length > 500) S.days = S.days.slice(-500); } }

/* ---------------- progress helpers ---------------- */
function doneCount() { return order.filter(function (l) { return S.done[l.id]; }).length; }
function unitProgress(u) { var d = u.lessons.filter(function (l) { return S.done[l.id]; }).length; return {d: d, n: u.lessons.length, s: d === 0 ? 0 : d === u.lessons.length ? 2 : 1}; }
function unitAvail(u) { return u.lessons.some(function (l) { return l.avail; }); }
function nextLesson() {
  if (S.last && lessonById[S.last] && !S.done[S.last] && lessonById[S.last].avail) return lessonById[S.last];
  var start = S.last && lessonById[S.last] ? order.indexOf(lessonById[S.last]) : 0;
  for (var i = 0; i < order.length; i++) { var l = order[(start + i) % order.length]; if (l.avail && !S.done[l.id]) return l; }
  return null;
}
function dueCards() { var t = today(); return Object.keys(S.cards).filter(function (id) { return cardsById[id] && S.cards[id].due <= t; }); }
function streak() {
  if (!S.days.length) return 0;
  var t = today(), last = S.days[S.days.length - 1];
  if (dayDiff(last, t) > 1) return 0;
  var n = 1;
  for (var i = S.days.length - 1; i > 0; i--) { if (dayDiff(S.days[i - 1], S.days[i]) === 1) n++; else break; }
  return n;
}

/* ---------------- small UI helpers ---------------- */
var toastTimer = null;
function toast(msg) { var t = $('#toast'); t.textContent = msg; t.classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(function () { t.classList.remove('show'); }, 2600); }
function copyText(text, label) {
  var done = function () { toast((label || 'Text') + ' copied'); };
  var fallback = function () {
    var ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    var ok = false; try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    toast(ok ? (label || 'Text') + ' copied' : 'Copying is blocked here: select the text and copy it yourself');
  };
  try { if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text).then(done, fallback); return; } } catch (e) { /* fall through */ }
  fallback();
}
var ICON = {
  check: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
  arrow: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  laptop: '<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="6" y="7" width="20" height="14" rx="2"/><path d="M3 25h26"/></svg>',
  browser: '<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="4" y="6" width="24" height="20" rx="3"/><path d="M4 11h24M8 8.5h1M11 8.5h1"/></svg>',
  phone: '<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="10" y="4" width="12" height="24" rx="3"/><path d="M15 24h2"/></svg>'
};

/* ---------------- labs (mounting) ---------------- */
var mounted = [];
function cleanupLabs() { mounted.forEach(function (m) { try { if (m && m.destroy) m.destroy(); } catch (e) { /* ignore */ } }); mounted = []; }
function mountLabs(root) {
  $$('.lab[data-lab]', root).forEach(function (el) {
    var id = el.getAttribute('data-lab'), meta = labById[id];
    var body = document.createElement('div'); body.className = 'labbody';
    el.insertBefore(body, el.firstChild);
    if (labsReady[id] && window.LABS && window.LABS[id]) {
      try { mounted.push(window.LABS[id].mount(body, meta)); }
      catch (e) { body.innerHTML = '<p class="lab-soon">This lab hit an error: ' + esc(e.message) + '</p>'; }
    } else {
      body.innerHTML = '<p class="lab-soon">' + esc(meta ? meta.title : id) + ': this interactive lab arrives in a later update of the course file.</p>';
    }
  });
}

/* ---------------- robot schematic ---------------- */
function robotSVG() {
  var g = function (u, inner) { return '<g class="part" data-u="' + u + '" tabindex="0" role="button">' + inner + '</g>'; };
  return '<svg class="robot" viewBox="0 24 640 344" role="group" aria-label="Robot schematic. Each part is a module of the course.">' +
  '<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect class="hatch-a" width="7" height="7" fill="#fff"/><rect class="hatch-b" width="2.6" height="7" fill="#17140f"/></pattern></defs>' +
  '<ellipse class="shadow" cx="300" cy="360" rx="214" ry="8" fill="#17140f" opacity=".22"/>' +
  '<path class="st" d="M24 356H616" fill="none"/>' +
  g('m08', '<path class="dash" d="M466 350C510 349 548 347 596 350"/><path class="st" d="M600 352V268" fill="none"/><path class="st f" d="M600 270L636 284L600 298Z"/>') +
  '<rect class="st neutral" x="262" y="146" width="56" height="96" rx="6"/>' +
  g('m06', '<path class="st" d="M236 98L219 52" fill="none"/><circle class="st f" cx="217" cy="46" r="8"/>') +
  '<path class="st neutral" d="M244 92A46 46 0 0 1 336 92Z"/>' +
  g('m10', '<path class="st thin" d="M266 64L290 56M266 64L290 76M266 82L290 56M266 82L290 76M290 56L314 64M290 56L314 82M290 76L314 64M290 76L314 82" fill="none"/>' +
    '<circle class="st f" cx="266" cy="64" r="5.5"/><circle class="st f" cx="266" cy="82" r="5.5"/><circle class="st f" cx="290" cy="56" r="5.5"/><circle class="st f" cx="290" cy="76" r="5.5"/><circle class="st f" cx="314" cy="64" r="5.5"/><circle class="st f" cx="314" cy="82" r="5.5"/>') +
  '<rect class="st neutral" x="224" y="92" width="132" height="58" rx="14"/>' +
  g('m16', '<rect class="st f" x="238" y="86" width="104" height="11" rx="4"/>') +
  g('m12', '<rect class="st f" x="234" y="104" width="32" height="32" rx="7"/><path class="st thin inv" d="M242 113h16M242 120h16M242 127h16" fill="none"/>') +
  g('m09', '<rect class="st f" x="278" y="104" width="28" height="22" rx="3"/><path class="st thin" d="M284 100v4M292 100v4M300 100v4M284 126v4M292 126v4M300 126v4" fill="none"/>') +
  g('m13', '<rect class="st f" x="272" y="134" width="40" height="9" rx="3"/>') +
  g('m11', '<circle class="st f" cx="335" cy="117" r="14"/><circle class="st inv" cx="339" cy="117" r="5" fill="none"/>') +
  g('m14', '<rect class="st f" x="270" y="160" width="40" height="34" rx="4"/><path class="st thin inv" d="M276 170l3 3 5-6M288 171h16M276 182l3 3 5-6M288 183h16" fill="none"/>') +
  g('m15', '<path class="st f" d="M290 203l4.1 8.3 9.2 1.3-6.6 6.5 1.6 9.1-8.3-4.3-8.3 4.3 1.6-9.1-6.6-6.5 9.2-1.3z"/>') +
  g('m03', '<rect class="st f" x="118" y="236" width="334" height="86" rx="16"/>') +
  g('m01', '<rect class="st f" x="232" y="252" width="100" height="50" rx="5"/><rect class="st thin inv" x="258" y="264" width="48" height="26" rx="2" fill="none"/><path class="st thin inv" d="M266 259v5M276 259v5M286 259v5M296 259v5M266 290v5M276 290v5M286 290v5M296 290v5" fill="none"/>') +
  g('car', '<rect class="st f" x="346" y="257" width="84" height="24" rx="4"/><circle class="st inv" cx="355" cy="269" r="2.2" fill="none"/><circle class="st inv" cx="421" cy="269" r="2.2" fill="none"/>') +
  '<circle class="tire" cx="190" cy="322" r="34"/><circle class="tire" cx="384" cy="322" r="34"/>' +
  g('m03', '<circle class="st f inv" cx="190" cy="322" r="20"/><circle class="st f inv" cx="384" cy="322" r="20"/>') +
  '<rect class="st neutral" x="346" y="222" width="32" height="16" rx="3"/>' +
  g('m07', '<rect class="st f" x="408" y="214" width="32" height="22" rx="5"/><path class="st thin" d="M448 219q8 6 0 12M457 213q13 12 0 24" fill="none"/>') +
  g('cap', '<rect class="st f" x="494" y="196" width="46" height="36" rx="3"/><path class="st inv" d="M494 214h46M517 196v36" fill="none"/>') +
  g('m04', '<path class="st" d="M362 224L432 150L516 180" fill="none" style="stroke-width:16"/><path class="fl" d="M362 224L432 150L516 180" fill="none" style="stroke-width:10;stroke-linecap:round;stroke-linejoin:round"/><path class="st" d="M508 184L504 203M524 184L528 203" fill="none"/>') +
  g('m05', '<circle class="st f" cx="190" cy="322" r="8"/><circle class="st f" cx="384" cy="322" r="8"/><circle class="st f" cx="362" cy="224" r="9"/><circle class="st f" cx="432" cy="150" r="9"/>') +
  g('m02', '<path class="st" d="M140 222H182M140 222V180" fill="none"/><path class="st f" d="M186 222l-10-6v12zM140 176l-6 10h12z"/><circle class="st f" cx="140" cy="222" r="5"/><text x="192" y="227">x</text><text x="128" y="176">y</text>') +
  '</svg>';
}
function wireRobot(root) {
  var svg = $('.robot', root), cap = $('.rcap .msg', root);
  if (!svg) return;
  var partsOf = function (u) { return $$('.part[data-u="' + u + '"]', svg); };
  D.units.forEach(function (u) {
    var p = unitProgress(u);
    partsOf(u.id).forEach(function (el) {
      el.classList.add('s' + p.s);
      el.setAttribute('aria-label', unitLabel(u) + ': ' + unitName(u) + ', the robot’s ' + u.robot.toLowerCase() + '. ' + p.d + ' of ' + p.n + ' lessons done.');
    });
  });
  var show = function (uid) {
    var u = unitById[uid], p = unitProgress(u);
    partsOf(uid).forEach(function (el) { el.classList.add('hl'); });
    cap.innerHTML = '<b>' + esc(unitLabel(u) + ': ' + unitName(u)) + '</b> <span>' + esc(u.robot) + ' · ' + p.d + ' of ' + p.n + ' lessons done</span>';
  };
  var hide = function (uid) { partsOf(uid).forEach(function (el) { el.classList.remove('hl'); }); };
  $$('.part', svg).forEach(function (el) {
    var uid = el.getAttribute('data-u');
    el.addEventListener('mouseenter', function () { show(uid); });
    el.addEventListener('mouseleave', function () { hide(uid); });
    el.addEventListener('focus', function () { show(uid); });
    el.addEventListener('blur', function () { hide(uid); });
    el.addEventListener('click', function () { location.hash = uid; });
    el.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); location.hash = uid; } });
  });
}

/* ---------------- sidebar ---------------- */
var openUnits = {};
function renderSide(cur) {
  var curUnit = cur && lessonById[cur] ? lessonById[cur].unit : (cur && unitById[cur] ? cur : null);
  if (curUnit) openUnits[curUnit] = true;
  var due = dueCards().length;
  var h = '<a class="navl' + (!cur || cur === 'home' ? ' on' : '') + '" href="#home">Home</a>' +
    '<a class="navl' + (cur === 'review' ? ' on' : '') + '" href="#review">Flashcard review<span class="count' + (due ? ' due' : '') + '">' + due + '</span></a>' +
    '<a class="navl' + (cur === 'labs' ? ' on' : '') + '" href="#labs">Interactive labs<span class="count">' + D.labsReady.length + '/' + D.labs.length + '</span></a>' +
    '<a class="navl' + (cur === 'projects' || (cur && projById[cur]) ? ' on' : '') + '" href="#projects">Projects<span class="count">' + D.projReady.length + '/' + D.projects.length + '</span></a>' +
    '<a class="navl' + (cur === 'play' ? ' on' : '') + '" href="#play">Python playground</a>';
  var lastPart = null;
  D.units.forEach(function (u) {
    if (u.part !== lastPart) { lastPart = u.part; var p = partById[u.part]; h += '<p class="ptitle">Part ' + p.num + ': ' + esc(p.title) + '</p>'; }
    var pr = unitProgress(u), av = unitAvail(u);
    h += '<details data-u="' + u.id + '"' + (openUnits[u.id] ? ' open' : '') + '><summary class="' + (curUnit === u.id ? 'on' : '') + '">' +
      '<span class="num s' + pr.s + (av ? '' : ' soon') + '">' + (u.id === 'cap' ? 'C' : u.id === 'car' ? '★' : u.num) + '</span><span>' + esc(unitName(u)) + '</span></summary><ol>' +
      '<li><a href="#' + u.id + '" class="' + (cur === u.id ? 'on' : '') + '"><span class="tick" style="border:0"></span><span>Module overview</span></a></li>';
    u.lessons.forEach(function (l) {
      h += '<li><a href="#' + l.id + '" class="' + (cur === l.id ? 'on' : '') + (l.avail ? '' : ' soon') + '"><span class="tick' + (S.done[l.id] ? ' done' : l.avail ? '' : ' soon') + '"></span><span>' + esc(l.title) + '</span></a></li>';
    });
    h += '</ol></details>';
  });
  h += '<h2>More</h2><a class="navl' + (cur === 'plan' ? ' on' : '') + '" href="#plan">Study plan</a>' +
    '<a class="navl' + (cur === 'glossary' ? ' on' : '') + '" href="#glossary">Glossary<span class="count">' + D.glossary.length + '</span></a>' +
    ((D.cheats || []).length ? '<a class="navl' + (cur === 'cheats' ? ' on' : '') + '" href="#cheats">Cheat sheets<span class="count">' + D.cheats.length + '</span></a>' : '') +
    '<a class="navl' + (cur === 'notes' ? ' on' : '') + '" href="#notes">Your notes<span class="count">' + Object.keys(S.notes).length + '</span></a>' +
    '<a class="navl' + (cur === 'backup' ? ' on' : '') + '" href="#backup">Progress and backup</a>' +
    '<a class="navl' + (cur === 'settings' ? ' on' : '') + '" href="#settings">Settings</a>';
  side.innerHTML = h;
  $$('details', side).forEach(function (d) { d.addEventListener('toggle', function () { openUnits[d.getAttribute('data-u')] = d.open; }); });
  var on = $('a.on', side) || $('summary.on', side);
  if (on && on.scrollIntoView && side.scrollHeight > side.clientHeight) { var r = on.getBoundingClientRect(), sr = side.getBoundingClientRect(); if (r.top < sr.top || r.bottom > sr.bottom) on.scrollIntoView({block: 'center'}); }
}
function updateMeter() {
  var d = doneCount();
  $('#topMeter .bar i').style.width = (100 * d / TOTAL).toFixed(1) + '%';
  $('#topMeter .txt').textContent = d + ' / ' + TOTAL + ' lessons';
}
function openSide() { side.classList.add('open'); scrim.hidden = false; $('#menuBtn').setAttribute('aria-expanded', 'true'); }
function closeSide() { side.classList.remove('open'); scrim.hidden = true; $('#menuBtn').setAttribute('aria-expanded', 'false'); }
$('#menuBtn').addEventListener('click', function () { if (side.classList.contains('open')) closeSide(); else openSide(); });
scrim.addEventListener('click', closeSide);

/* ---------------- study plan ---------------- */
var PLAN = [
  [1, 'm01', 'Python from zero, lessons 1–3. Project 1, tasks 1–3.'],
  [2, 'm01', 'Python from zero, lessons 4–5. Finish Project 1.'],
  [3, 'm02', 'Math for robots and AI. Project 2.'],
  [4, 'm03', 'How robots work. Project 3. Read Career lesson 1.'],
  [5, 'm04', 'Robot arms. Project 4.'],
  [6, 'm05', 'Control. Project 5.'],
  [7, 'm06', 'Uncertainty and estimation. Project 6.'],
  [8, 'm07', 'Localization and mapping. Project 7.'],
  [9, 'm08', 'Planning. Project 8.'],
  [10, 'm09', 'Learning from data. Project 9.'],
  [11, 'm10', 'Neural networks. Project 10.'],
  [12, 'm11', 'Robot vision. Project 11. Read Career lesson 2.'],
  [13, 'm12', 'Language models from scratch. Project 12.'],
  [14, 'm13', 'Using LLMs well. Project 13.'],
  [15, 'm14', 'Agents and tool use. Project 14.'],
  [16, 'm15', 'Reinforcement learning. Project 15.'],
  [17, 'm16', 'Robot foundation models and the real-world stack. Project 16.'],
  [18, 'cap', 'Capstone: Warehouse Rover. Career lesson 3.']
];
function currentWeek() { if (!S.start) return 1; return Math.min(18, Math.floor(dayDiff(S.start, today()) / 7) + 1); }
function planTable() {
  var wk = currentWeek();
  return '<div class="scroll"><table><thead><tr><th>Week</th><th>Focus</th><th>What to do</th></tr></thead><tbody>' +
    PLAN.map(function (r) { var u = unitById[r[1]]; return '<tr class="' + (S.start && r[0] === wk ? 'now' : '') + '"><td class="wk">' + r[0] + '</td><td><a href="#' + u.id + '">' + esc(unitName(u)) + '</a></td><td>' + esc(r[2]) + '</td></tr>'; }).join('') +
    '</tbody></table></div>';
}

/* ---------------- views ---------------- */
function setTitle(t) { document.title = t ? t + ' · Build a Robot Brain' : 'Build a Robot Brain'; }
function after(cur) { renderSide(cur); updateMeter(); window.scrollTo(0, 0); try { main.focus({preventScroll: true}); } catch (e) { main.focus(); } }

function viewHome() {
  var nx = nextLesson(), d = doneCount(), due = dueCards().length, st = streak();
  var nxHtml = nx ? '<p class="k">' + (d ? 'Continue where you left off' : 'Start here') + ' · ' + esc(unitLabel(unitById[nx.unit])) + '</p><p class="t">' + esc(nx.title) + '</p><a class="btn" href="#' + nx.id + '">' + (d ? 'Continue' : 'Start lesson 1') + ICON.arrow + '</a>'
    : '<p class="k">All available lessons done</p><p class="t">Brilliant work</p><a class="btn" href="#review">Review flashcards</a>';
  var h = '<section class="hero"><div class="htitle"><h1>Build a Robot Brain</h1><p class="sub">' + esc(D.course.subtitle) + ' From your first line of Python to an AI agent driving a robot.</p></div>' +
    '<div class="next">' + nxHtml + '<div class="stats"><span><b>' + d + '</b>of ' + TOTAL + ' lessons</span><span><b>' + due + '</b>cards due</span><span><b>' + st + '</b>day streak</span></div></div>' +
    robotSVG() +
    '<div class="rcap"><span class="msg">Every part of this robot is a module. It fills in as you finish lessons. Tap a part to open it.</span>' +
    '<span class="legend"><span><i></i>not started</span><span><i class="h"></i>in progress</span><span><i class="d"></i>complete</span></span></div></section>';
  h += '<div class="page"><section class="section" style="margin-top:8px"><h2>Course map</h2><p class="lede">' + TOTAL + ' lessons, ' + D.projects.length + ' projects and ' + D.labs.length +
    ' labs in five parts. Each module builds on the one before, so take them in order.</p>';
  var lastPart = null;
  D.units.forEach(function (u) {
    if (u.part !== lastPart) {
      if (lastPart) h += '</div>';
      lastPart = u.part; var p = partById[u.part];
      h += '<div class="partband"><h3>Part ' + p.num + ': ' + esc(p.title) + '</h3><p class="pb">' + esc(p.weeks) + ' · ' + esc(p.blurb) + '</p>';
    }
    var pr = unitProgress(u), av = unitAvail(u);
    h += '<a class="mrow" href="#' + u.id + '"><span class="n">' + (u.id === 'cap' ? 'C' : u.id === 'car' ? '★' : u.num) + '</span><span><span class="tt">' + esc(unitName(u)) + '</span>' +
      (av ? '' : '<span class="soonpill">next updates</span>') + '<br><span class="bl">' + esc(u.blurb) + '</span></span>' +
      '<span class="pg">' + pr.d + ' of ' + pr.n + ' lessons<span class="bar"><i style="width:' + (100 * pr.d / pr.n) + '%"></i></span></span></a>';
  });
  h += '</div></section>';
  h += '<section class="section"><h2>Learn anywhere, offline</h2><div class="devices">' +
    '<div class="card"><h3>' + ICON.phone + 'Install the app</h3><p>On a phone, tablet or laptop, install the course as an app. Lessons, labs, quizzes, flashcards, Python and every project then work with no internet.</p><div class="inst"></div></div>' +
    '<div class="card"><h3>' + ICON.browser + 'Code in the app</h3><p>' + (SITE ? 'Run every code example with ▶ Run, experiment in the <a href="#play">Python playground</a>, and build each project in its workspace, with tests that tick off tasks as you finish them.' : 'Lessons, labs, quizzes, flashcards and notes all work in this file. Running code needs the app or the website.') + '</p></div>' +
    '<div class="card"><h3>' + ICON.laptop + 'Laptop with Python</h3><p>Prefer your own editor? Download a project as a .zip from its workspace (or the whole course from the website) and run <code>python3 check.py p01</code>. Nothing needs installing.</p></div>' +
    '</div><p class="notice" style="margin-top:14px">Your progress, quiz answers, notes, flashcards and code are saved on this device' + (storeOK ? '' : ' <strong>(storage is blocked here, so progress will not be kept: use Progress and backup)</strong>') +
    '. Move them to another device with a file from <a href="#backup">Progress and backup</a>.</p></section>';
  h += '<section class="section"><h2>Your 18-week plan</h2><p class="lede">About 6–7 hours a week: three or four lessons, the module’s project, and ten minutes of flashcards most days. In a hurry? Do two modules a week and finish in nine.</p>' + planTable() + '</section></div>';
  main.innerHTML = h;
  wireRobot(main);
  paintInstall();
  setTitle('');
  after('home');
}

function crumbFor(u) { var p = partById[u.part]; return 'Part ' + p.num + ': ' + esc(p.title) + ' · ' + esc(u.week); }

function viewUnit(uid) {
  var u = unitById[uid], pr = unitProgress(u), tpl = document.getElementById('t-intro-' + uid);
  var first = u.lessons.filter(function (l) { return l.avail && !S.done[l.id]; })[0] || u.lessons.filter(function (l) { return l.avail; })[0];
  var h = '<div class="page"><div class="read"><p class="crumb">' + crumbFor(u) + '</p><h1>' + esc(unitLabel(u) + ': ' + unitName(u)) + '</h1>' +
    '<div class="meta"><span>' + u.lessons.length + ' lessons</span><span>' + pr.d + ' done</span>' + (u.project ? '<span>Project ' + pnum(u.project) + '</span>' : '') + '<span>Robot part: ' + esc(u.robot.toLowerCase()) + '</span></div>' +
    '<article class="lesson" id="introBody"></article>' +
    '<section class="section"><h2>Lessons</h2><ol class="ulist">' +
    u.lessons.map(function (l) {
      return '<li><a href="#' + l.id + '"><span class="tick' + (S.done[l.id] ? ' done' : l.avail ? '' : ' soon') + '"></span><span class="' + (l.avail ? '' : 'soon') + '">' + esc(l.title) + '</span><span class="mins">' + (l.avail ? 'about ' + l.min + ' min' : 'next update') + '</span></a></li>';
    }).join('') + '</ol>';
  if (first) h += '<p><a class="btn" href="#' + first.id + '">' + (pr.d ? 'Continue the module' : 'Start the module') + ICON.arrow + '</a></p>';
  else h += '<p class="notice">This module’s lessons arrive in a later update of the course file. The overview above tells you what is coming.</p>';
  h += '</section>';
  if (u.labs.length) h += '<section class="section"><h2>Labs</h2><div class="chips">' + u.labs.map(function (id) { var l = labById[id]; return '<a class="chip' + (labsReady[id] ? '' : ' soon') + '" href="#lab-' + id + '">' + esc(l.title) + '</a>'; }).join('') + '</div></section>';
  if (u.project) { var p = projById[u.project]; h += '<section class="section"><h2>Project</h2><a class="card' + (projReady[p.id] ? '' : ' soon') + '" href="#' + p.id + '"><span class="tag">Project ' + pnum(p.id) + ' · about ' + p.hours + ' hours</span><h3>' + esc(p.title) + '</h3><p>' + esc(p.desc) + '</p></a></section>'; }
  h += '</div></div>';
  main.innerHTML = h;
  var body = $('#introBody');
  if (tpl) body.appendChild(tpl.content.cloneNode(true)); else body.innerHTML = '<p>' + esc(u.blurb) + '</p>';
  setTitle(unitName(u));
  after(uid);
}

function enhance(root) {
  $$('table', root).forEach(function (t) { if (!t.parentElement.classList.contains('tablewrap') && !t.closest('.scroll')) { var w = document.createElement('div'); w.className = 'tablewrap'; t.parentNode.insertBefore(w, t); w.appendChild(t); } });
  $$('pre', root).forEach(function (pre) {
    if (pre.classList.contains('output') || pre.closest('.q')) return;
    var host = pre.parentElement && pre.parentElement.classList.contains('sourceCode') ? pre.parentElement : pre;
    if ($('.copy', host)) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'copy'; b.textContent = 'Copy';
    b.addEventListener('click', function () { copyText(pre.innerText.replace(/\n$/, ''), 'Code'); });
    host.insertBefore(b, host.firstChild);
  });
  $$('.build', root).forEach(function (bx) {
    var pid = bx.getAttribute('data-project'); if (!pid || !projById[pid]) return;
    var a = document.createElement('p'); a.className = 'projlink';
    a.innerHTML = '<a class="btn ghost small" href="#' + pid + '">Open Project ' + pnum(pid) + ': ' + esc(projById[pid].title) + '</a>';
    bx.appendChild(a);
  });
}

function wireQuiz(sec, lid) {
  var qs = $$('.q', sec), scoreEl = $('.quiz-score', sec);
  var score = function () {
    var a = S.quiz[lid] || {}, n = 0, right = 0;
    qs.forEach(function (q) { var k = q.getAttribute('data-q'); if (a[k] !== undefined) { n++; if (+a[k] === +q.getAttribute('data-answer')) right++; } });
    scoreEl.innerHTML = n ? right + ' of ' + qs.length + ' correct' + (n < qs.length ? ' so far' : '') + (n === qs.length ? ' · <button type="button" class="btn ghost small q-redo">Try again</button>' : '') : qs.length + ' questions. Pick an answer to see the explanation.';
    var redo = $('.q-redo', scoreEl);
    if (redo) redo.addEventListener('click', function () { delete S.quiz[lid]; save(); qs.forEach(reset); score(); });
  };
  var reset = function (q) { q.classList.remove('answered'); $$('.opt', q).forEach(function (o) { o.classList.remove('right', 'wrong'); o.removeAttribute('aria-disabled'); }); $('.q-why', q).hidden = true; };
  var show = function (q, choice) {
    var ans = +q.getAttribute('data-answer');
    q.classList.add('answered');
    $$('.opt', q).forEach(function (o, i) { o.classList.toggle('right', i === ans); o.classList.toggle('wrong', i === +choice && +choice !== ans); o.setAttribute('aria-disabled', 'true'); });
    $('.q-why', q).hidden = false;
  };
  qs.forEach(function (q) {
    var k = q.getAttribute('data-q'), saved = (S.quiz[lid] || {})[k];
    if (saved !== undefined) show(q, saved);
    $$('.opt', q).forEach(function (o, i) {
      o.addEventListener('click', function () {
        if (q.classList.contains('answered')) return;
        S.quiz[lid] = S.quiz[lid] || {}; S.quiz[lid][k] = i; touchDay(); save(); show(q, i); score();
      });
    });
  });
  score();
}

function addCards(lid) {
  var n = 0, t = today();
  D.cards.forEach(function (c) { if (c.l === lid && !S.cards[c.id]) { S.cards[c.id] = {b: 0, due: t}; n++; } });
  return n;
}

function viewLesson(lid) {
  var l = lessonById[lid], u = unitById[l.unit], idx = order.indexOf(l);
  var prev = order[idx - 1], next = order[idx + 1];
  var pn = '<nav class="pn" aria-label="Previous and next lesson">' +
    (prev ? '<a href="#' + prev.id + '"><small>Previous</small><span>' + esc(prev.title) + '</span></a>' : '<span></span>') +
    (next ? '<a class="nx" href="#' + next.id + '"><small>Next' + (next.unit !== l.unit ? ': ' + esc(unitLabel(unitById[next.unit])) : '') + '</small><span>' + esc(next.title) + '</span></a>' : '') + '</nav>';
  var head = '<p class="crumb"><a href="#' + u.id + '">' + esc(unitLabel(u) + ': ' + unitName(u)) + '</a> · Lesson ' + (l.idx + 1) + ' of ' + u.lessons.length + '</p><h1>' + esc(l.title) + '</h1>';
  if (!l.avail) {
    main.innerHTML = '<div class="page"><div class="read">' + head + '<p class="notice">This lesson arrives in a later update of the course file (about ' + l.min + ' minutes of material). The <a href="#' + u.id + '">module overview</a> describes what it covers. Until then, keep going with the lessons that are ready, or review your flashcards.</p>' + pn + '</div></div>';
    setTitle(l.title); after(lid); return;
  }
  var meta = D.avail[lid];
  S.last = lid; touchDay(); save();
  main.innerHTML = '<div class="page"><div class="read">' + head +
    '<div class="meta"><span>About ' + l.min + ' min</span>' + (meta.q ? '<span>' + meta.q + ' quiz questions</span>' : '') + (meta.c ? '<span>' + meta.c + ' flashcards</span>' : '') + (meta.labs.length ? '<span>Interactive lab</span>' : '') + '</div>' +
    '<article class="lesson" id="lessonBody"></article>' +
    '<section class="lfoot"><div class="notes"><label for="notes">Your notes <span id="noteState"></span></label><textarea id="notes" placeholder="Questions, insights, things to try. Saved in this browser."></textarea></div>' +
    '<div class="donebar"><button type="button" class="btn" id="doneBtn"></button><span id="doneMsg" class="meta" style="margin:0"></span></div>' + pn + '</section></div></div>';
  var body = $('#lessonBody');
  body.appendChild(document.getElementById('t-' + lid).content.cloneNode(true));
  enhance(body);
  enhanceSnips(body, lid);
  $$('.quiz', body).forEach(function (q) { wireQuiz(q, lid); });
  mountLabs(body);
  var ta = $('#notes'), ns = $('#noteState'), timer = null;
  ta.value = S.notes[lid] || '';
  ta.addEventListener('input', function () { clearTimeout(timer); ns.textContent = 'saving…'; timer = setTimeout(function () { if (ta.value) S.notes[lid] = ta.value; else delete S.notes[lid]; save(); ns.textContent = storeOK ? 'saved' : 'not saved: storage blocked'; }, 400); });
  var btn = $('#doneBtn'), msg = $('#doneMsg');
  var paint = function () {
    var d = !!S.done[lid];
    btn.className = 'btn' + (d ? ' done' : '');
    btn.innerHTML = d ? ICON.check + 'Lesson complete' : 'Mark lesson complete';
    msg.textContent = d ? 'Finished ' + S.done[lid] + '. Click again to undo.' : (meta.c ? 'Adds this lesson’s ' + meta.c + ' flashcards to your review deck.' : '');
  };
  btn.addEventListener('click', function () {
    if (S.done[lid]) { delete S.done[lid]; save(); paint(); renderSide(lid); updateMeter(); return; }
    S.done[lid] = today(); touchDay(); var n = addCards(lid); save(); paint(); renderSide(lid); updateMeter();
    var pr = unitProgress(u);
    toast(pr.s === 2 ? unitLabel(u) + ' complete: the robot’s ' + u.robot.toLowerCase() + ' is installed.' : 'Lesson complete' + (n ? '. ' + n + ' flashcards added to review.' : '.'));
  });
  paint();
  setTitle(l.title);
  after(lid);
}

function viewProjects() {
  var h = '<div class="page"><h1>Projects</h1><p class="lede">Hands-on builds in plain Python (standard library only, nothing to install). Each has starter code with TODOs, tests that tell you when a task is done, a reference solution and a demo that draws your results.</p>' +
    runBox() + '<div class="grid" style="margin-top:22px">' +
    D.projects.map(function (p) { var u = unitById[p.unit]; return '<a class="card' + (projReady[p.id] ? '' : ' soon') + '" href="#' + p.id + '"><span class="tag">Project ' + pnum(p.id) + ' · ' + esc(unitLabel(u)) + ' · about ' + p.hours + ' h' + (projReady[p.id] ? '' : ' · next updates') + (S.tests[p.id] ? ' · ' + testSummary(p.id) : '') + '</span><h3>' + esc(p.title) + '</h3><p>' + esc(p.desc) + '</p></a>'; }).join('') +
    '</div></div>';
  main.innerHTML = h; setTitle('Projects'); after('projects');
}
function runBox() {
  if (SITE) return '<div class="notice"><strong>Work on projects right here.</strong> Each project has a workspace: edit the starter code, press <em>Run tests</em> to see which tasks pass, and <em>Run demo</em> to draw your results, all offline. <em>Download .zip</em> takes your code to a laptop, where <code>python3 check.py p01</code> runs the same tests.</div>';
  return '<div class="notice"><strong>How to run a project.</strong> Unzip the course on your laptop, open a terminal in the <code>projects</code> folder and run <code>python check.py p01</code> (on macOS and Linux it may be <code>python3</code>; on Windows, <code>py</code>). The checker lists each task as PASS or FAIL. Add <code>--solution</code> to test the reference solution instead of your code.</div>';
}
function viewProject(pid) {
  var p = projById[pid], u = unitById[p.unit], tpl = document.getElementById('t-proj-' + pid);
  var h = '<div class="page"><div class="read"><p class="crumb"><a href="#projects">Projects</a> · <a href="#' + u.id + '">' + esc(unitLabel(u) + ': ' + unitName(u)) + '</a></p>';
  if (!tpl) {
    h += '<h1>' + esc(p.title) + '</h1><p class="notice">This project arrives with ' + esc(unitLabel(u)) + ' in a later update. ' + esc(p.desc) + '</p></div></div>';
    main.innerHTML = h; setTitle(p.title); after(pid); return;
  }
  h += '<div class="meta"><span>Project ' + pnum(pid) + '</span><span>About ' + p.hours + ' hours</span><span>Folder: projects/' + esc(p.dir) + '</span>' + (S.tests[pid] ? '<span>' + testSummary(pid) + '</span>' : '') + '</div>' +
    (SITE ? '<p><a class="btn orange" href="#' + pid + '/code">Open the workspace' + ICON.arrow + '</a></p>' : '') + runBox() + '<article class="lesson" id="projBody" style="margin-top:20px"></article></div></div>';
  main.innerHTML = h;
  var body = $('#projBody'); body.appendChild(tpl.content.cloneNode(true)); enhance(body);
  setTitle(p.title); after(pid);
}

function viewLabs() {
  var h = '<div class="page"><h1>Interactive labs</h1><p class="lede">Simulations you can poke at, in the page, with no internet. Each lab also appears inside its lesson with guided experiments.</p><div class="grid" style="margin-top:22px">' +
    D.labs.map(function (l) { var u = unitById[l.unit], r = labsReady[l.id]; return '<a class="card' + (r ? '' : ' soon') + '" href="#lab-' + l.id + '"><span class="tag">' + esc(unitLabel(u)) + (r ? '' : ' · next updates') + '</span><h3>' + esc(l.title) + '</h3><p>' + esc(l.desc) + '</p></a>'; }).join('') + '</div></div>';
  main.innerHTML = h; setTitle('Labs'); after('labs');
}
function viewLab(id) {
  var l = labById[id], u = unitById[l.unit], les = lessonById[l.lesson];
  main.innerHTML = '<div class="page"><p class="crumb"><a href="#labs">Labs</a> · ' + esc(unitLabel(u) + ': ' + unitName(u)) + '</p><h1>' + esc(l.title) + '</h1><p class="lede">' + esc(l.desc) + '</p>' +
    '<div class="lab" data-lab="' + id + '"></div><p>Guided experiments for this lab are in the lesson <a href="#' + les.id + '">' + esc(les.title) + '</a>.</p></div>';
  mountLabs(main); setTitle(l.title); after('labs');
}

/* ---------------- flashcard review ---------------- */
var INTERVAL = [0, 1, 3, 7, 14, 30];
var rv = {mode: 'due', unit: 'all', queue: [], cur: null, flipped: false};
function buildQueue() {
  var t = today();
  if (rv.mode === 'due') rv.queue = Object.keys(S.cards).filter(function (id) { return cardsById[id] && S.cards[id].due <= t && (rv.unit === 'all' || lessonById[cardsById[id].l].unit === rv.unit); });
  else rv.queue = D.cards.filter(function (c) { return rv.unit === 'all' || lessonById[c.l].unit === rv.unit; }).map(function (c) { return c.id; });
  for (var i = rv.queue.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var x = rv.queue[i]; rv.queue[i] = rv.queue[j]; rv.queue[j] = x; }
  rv.cur = rv.queue.shift() || null; rv.flipped = false;
}
function viewReview() {
  var unitsWithCards = D.units.filter(function (u) { return D.cards.some(function (c) { return lessonById[c.l].unit === u.id; }); });
  var deck = Object.keys(S.cards).filter(function (id) { return cardsById[id]; });
  var mastered = deck.filter(function (id) { return S.cards[id].b >= 4; }).length;
  main.innerHTML = '<div class="page"><h1>Flashcard review</h1><p class="lede">A few minutes a day beats an hour once a week. Cards join your deck when you finish a lesson, then come back after 1, 3, 7, 14 and 30 days as you get them right.</p>' +
    '<div class="rv" style="margin-top:20px"><div><div class="labctl" style="margin:0 0 14px"><label>Cards<select id="rvMode"><option value="due">Due today</option><option value="all">Practise all (no schedule)</option></select></label>' +
    '<label>Module<select id="rvUnit"><option value="all">All modules</option>' + unitsWithCards.map(function (u) { return '<option value="' + u.id + '">' + esc(unitLabel(u) + ': ' + unitName(u)) + '</option>'; }).join('') + '</select></label></div><div id="rvCard"></div></div>' +
    '<div class="rstats"><div class="stat"><b>' + dueCards().length + '</b><span>due today</span></div><div class="stat"><b>' + deck.length + '</b><span>in your deck of ' + D.cards.length + '</span></div><div class="stat"><b>' + mastered + '</b><span>well learned (14+ day interval)</span></div></div></div></div>';
  $('#rvMode').value = rv.mode; $('#rvUnit').value = rv.unit;
  $('#rvMode').addEventListener('change', function (e) { rv.mode = e.target.value; buildQueue(); drawCard(); });
  $('#rvUnit').addEventListener('change', function (e) { rv.unit = e.target.value; buildQueue(); drawCard(); });
  buildQueue(); drawCard(); setTitle('Flashcard review'); after('review');
}
function drawCard() {
  var box = $('#rvCard'); if (!box) return;
  if (!rv.cur) {
    box.innerHTML = '<div class="empty">' + (rv.mode === 'due' ? (D.cards.length ? 'No cards due right now. Finish a lesson to add its cards, or switch to “Practise all”.' : 'Flashcards arrive with the lessons.') : 'No cards in this module yet.') + '</div>';
    return;
  }
  var c = cardsById[rv.cur], l = lessonById[c.l], u = unitById[l.unit];
  box.innerHTML = '<div class="fcard"><div class="fm"><span>' + esc(unitLabel(u)) + ' · ' + esc(l.title) + '</span><span>' + (rv.queue.length + 1) + ' left</span></div>' +
    '<div class="ff">' + c.f + '</div>' + (rv.flipped ? '<div class="fb">' + c.b + '</div>' : '') +
    '<div class="acts">' + (rv.flipped ? (rv.mode === 'due' ? '<button type="button" class="btn ghost" data-g="0">Again</button><button type="button" class="btn" data-g="1">Got it</button><button type="button" class="btn ghost" data-g="2">Easy</button>' : '<button type="button" class="btn" data-g="n">Next card</button>') : '<button type="button" class="btn orange" id="flip">Show answer</button>') + '</div></div>';
  var flip = $('#flip', box); if (flip) { flip.addEventListener('click', function () { rv.flipped = true; drawCard(); }); flip.focus(); }
  $$('[data-g]', box).forEach(function (b) { b.addEventListener('click', function () { grade(b.getAttribute('data-g')); }); });
}
function grade(g) {
  if (g !== 'n') {
    var st = S.cards[rv.cur] || {b: 0, due: today()};
    if (g === '0') { st.b = 1; st.due = today(); rv.queue.push(rv.cur); }
    else { st.b = Math.min(5, st.b + (g === '2' ? 2 : 1)); st.due = addDays(today(), INTERVAL[st.b]); }
    S.cards[rv.cur] = st; touchDay(); save(); renderSide('review');
  }
  rv.cur = rv.queue.shift() || null; rv.flipped = false; drawCard();
}

/* ---------------- glossary, plan, backup ---------------- */
function viewGlossary(q0) {
  main.innerHTML = '<div class="page"><div class="read"><h1>Glossary</h1><p class="lede">' + D.glossary.length + ' terms from across the course, each linked to the module that introduces it.</p><input type="search" id="gq" placeholder="Filter terms" aria-label="Filter glossary terms"><div class="gl" id="gl"></div></div></div>';
  var draw = function () {
    var q = $('#gq').value.trim().toLowerCase();
    var items = D.glossary.filter(function (g) { return !q || g.t.toLowerCase().indexOf(q) >= 0; });
    $('#gl').innerHTML = items.length ? '<dl>' + items.map(function (g) { var u = unitById[g.u]; return '<dt>' + esc(g.t) + '</dt><dd>' + g.d + (u ? ' <a href="#' + u.id + '">' + esc(unitLabel(u)) + '</a>' : '') + '</dd>'; }).join('') + '</dl>' : '<p class="empty">No matching terms.</p>';
  };
  $('#gq').value = q0 || '';
  $('#gq').addEventListener('input', draw); draw(); setTitle('Glossary'); after('glossary');
}
function viewCheats(id) {
  var list = D.cheats || [], h = '<div class="page"><div class="read">';
  if (id) {
    var i = list.map(function (c) { return c[0]; }).indexOf(id), tpl = document.getElementById('t-' + id);
    h += '<p class="crumb"><a href="#cheats">Cheat sheets</a> · ' + (i + 1) + ' of ' + list.length + '</p><h1>' + esc(list[i][1]) + '</h1><div class="cheat" id="cheatBody"></div>';
    h += '<nav class="pn">' + (i > 0 ? '<a href="#' + list[i - 1][0] + '">← ' + esc(list[i - 1][1]) + '</a>' : '<span></span>') +
      (i < list.length - 1 ? '<a href="#' + list[i + 1][0] + '">' + esc(list[i + 1][1]) + ' →</a>' : '<span></span>') + '</nav></div></div>';
    main.innerHTML = h;
    $('#cheatBody').appendChild(tpl.content.cloneNode(true));
    enhance($('#cheatBody'));
    setTitle(list[i][1]);
  } else {
    h += '<h1>Cheat sheets</h1><p class="lede">One page per area of the course: the formulas, patterns and commands you will look up again and again.</p><ol class="cheatlist">' +
      list.map(function (c) { return '<li><a href="#' + c[0] + '">' + esc(c[1]) + '</a></li>'; }).join('') + '</ol></div></div>';
    main.innerHTML = h;
    setTitle('Cheat sheets');
  }
  after('cheats');
}
function viewPlan() {
  main.innerHTML = '<div class="page"><div class="read"><h1>Study plan</h1><p class="lede">18 weeks at about 6–7 hours a week. Your current week is highlighted once you start.</p>' + planTable() +
    '<section class="section"><h2>How to study so it sticks</h2><ul class="lesson"><li><strong>Type the code yourself.</strong> Reading code feels like understanding; typing and breaking it is understanding.</li><li><strong>Do the quiz before re-reading.</strong> Trying to recall is what makes memories stick.</li><li><strong>Ten minutes of flashcards most days</strong> keeps earlier modules alive while you learn new ones.</li><li><strong>Use the notes box</strong> for questions you will want to look up when you are back online.</li><li><strong>Finish every project.</strong> They are your portfolio, and Module 17 assembles them into one robot.</li></ul></section></div></div>';
  setTitle('Study plan'); after('plan');
}
function encodeState() { return btoa(unescape(encodeURIComponent(JSON.stringify(S)))); }
function viewBackup() {
  var d = doneCount(), deck = Object.keys(S.cards).length, notes = Object.keys(S.notes).length;
  main.innerHTML = '<div class="page"><div class="read"><h1>Progress and backup</h1>' +
    '<div class="meta"><span>' + d + ' of ' + TOTAL + ' lessons done</span><span>' + deck + ' flashcards in deck</span><span>' + notes + ' lessons with notes</span><span>' + S.days.length + ' study days</span></div>' +
    (storeOK ? '' : '<p class="notice">This viewer blocks browser storage, so progress disappears when you close it. Copy a backup code before leaving.</p>') +
    '<section class="section" style="margin-top:20px"><h2>Your backup code</h2><p>This code holds all your progress, quiz answers, notes and flashcard schedule. Copy it somewhere safe, or paste it into another copy of the course (a newer version, or another device).</p>' +
    '<textarea id="bk" readonly aria-label="Backup code"></textarea><p><button type="button" class="btn" id="bkCopy">Copy code</button></p></section>' +
    '<section class="section"><h2>Restore from a code</h2><p>Pasting a code replaces the progress in this browser.</p><textarea id="rs" aria-label="Paste a backup code"></textarea><p><button type="button" class="btn ghost" id="rsGo">Restore</button> <span id="rsMsg"></span></p></section>' +
    fullBackupHTML() +
    '<section class="section"><h2>Start over</h2><p>Erase all progress in this browser.</p><p id="resetBox"><button type="button" class="btn ghost" id="reset">Erase progress</button></p></section></div></div>';
  $('#bk').value = encodeState();
  wireFullBackup();
  $('#bkCopy').addEventListener('click', function () { copyText($('#bk').value, 'Backup code'); });
  $('#rsGo').addEventListener('click', function () {
    try {
      var obj = JSON.parse(decodeURIComponent(escape(atob($('#rs').value.trim()))));
      if (!obj || typeof obj !== 'object' || !obj.done) throw new Error('not a course backup');
      S = Object.assign(blank(), obj); if (!S.tests) S.tests = {}; save(); viewBackup(); toast('Progress restored');
    } catch (e) { $('#rsMsg').textContent = 'That code did not work: ' + e.message; }
  });
  $('#reset').addEventListener('click', function () {
    $('#resetBox').innerHTML = '<span>Really erase everything?</span> <button type="button" class="btn" id="resetYes" style="background:var(--red);border-color:var(--red)">Yes, erase</button> <button type="button" class="btn ghost" id="resetNo">Cancel</button>';
    $('#resetYes').addEventListener('click', function () { S = blank(); save(); viewBackup(); toast('Progress erased'); });
    $('#resetNo').addEventListener('click', viewBackup);
  });
  setTitle('Progress and backup'); after('backup');
}

/* ---------------- display settings ---------------- */
var PKEY = 'brb.prefs';
var PREFS = [
  {k: 'theme', t: 'Theme', h: 'System follows your device’s light or dark setting.', d: 'system', o: [['system', 'System'], ['light', 'Light'], ['dark', 'Dark']]},
  {k: 'size', t: 'Text size', h: 'Scales lesson text, code and the contents list.', d: 's100', o: [['s87', 'Small'], ['s100', 'Standard'], ['s112', 'Large'], ['s125', 'Larger'], ['s140', 'Largest']]},
  {k: 'font', t: 'Typeface', h: 'Legible uses wide, open letters (Atkinson Hyperlegible if you have it installed, otherwise Verdana).', d: 'sans', o: [['sans', 'Sans serif'], ['serif', 'Serif'], ['legible', 'Legible']]},
  {k: 'spacing', t: 'Line spacing', h: '', d: 'normal', o: [['compact', 'Compact'], ['normal', 'Standard'], ['relaxed', 'Relaxed'], ['loose', 'Loose']]},
  {k: 'width', t: 'Reading width', h: 'How wide lines of lesson text may grow on a big screen.', d: 'normal', o: [['narrow', 'Narrow'], ['normal', 'Standard'], ['wide', 'Wide'], ['full', 'Full']]},
  {k: 'contrast', t: 'Contrast', h: 'High contrast darkens secondary text and borders.', d: 'normal', o: [['normal', 'Standard'], ['high', 'High']]},
  {k: 'wrap', t: 'Long code lines', h: 'Wrapping avoids sideways scrolling on a phone; scrolling keeps the code layout exact.', d: 'off', o: [['off', 'Scroll sideways'], ['on', 'Wrap']]},
  {k: 'rail', t: 'Contents list on wide screens', h: 'Hide it for a focused, centred page; the menu button still opens it.', d: 'show', o: [['show', 'Always shown'], ['hide', 'Hidden']]},
  {k: 'motion', t: 'Motion', h: 'Reduce turns off sliding and fading effects in the page (labs still animate when you press Run).', d: 'system', o: [['system', 'Follow device'], ['reduce', 'Reduce']]}
];
var P = {};
try { P = JSON.parse(localStorage.getItem(PKEY) || '{}') || {}; } catch (e) { P = {}; }
function prefVal(k) { var def = PREFS.filter(function (x) { return x.k === k; })[0]; return P[k] || (def && def.d); }
function applyPrefs() {
  var root = document.documentElement;
  PREFS.forEach(function (x) { var v = P[x.k]; if (v && v !== x.d) root.setAttribute('data-' + x.k, v); else root.removeAttribute('data-' + x.k); });
}
function savePrefs() { try { localStorage.setItem(PKEY, JSON.stringify(P)); } catch (e) { /* storage blocked: kept for this visit only */ } }
applyPrefs();
function viewSettings() {
  var h = '<div class="page"><div class="read prefs"><h1>Settings</h1>' +
    '<p class="lede">Make the course comfortable to read. Changes apply straight away and are saved in this browser on this device.</p>' +
    (storeOK ? '' : '<p class="notice">This viewer blocks browser storage, so these settings last only until you close it.</p>') +
    appBoxHTML() +
    '<div class="preview lesson" aria-label="Preview"><p><strong>Preview.</strong> A robot that knows where it is can plan where to go. The particle filter keeps hundreds of guesses and lets the lidar vote on them.</p>' +
    '<pre><code>weights = [likelihood(scan, p) for p in particles]  # one vote per particle, from the lidar scan</code></pre></div>';
  PREFS.forEach(function (x) {
    var cur = prefVal(x.k);
    h += '<fieldset><legend>' + esc(x.t) + '</legend>' + (x.h ? '<p class="hint">' + esc(x.h) + '</p>' : '') + '<div class="seg">' +
      x.o.map(function (o) { var on = o[0] === cur; return '<label class="' + (on ? 'on' : '') + '"><input type="radio" name="pf-' + x.k + '" value="' + o[0] + '"' + (on ? ' checked' : '') + '><span>' + esc(o[1]) + '</span></label>'; }).join('') +
      '</div></fieldset>';
  });
  h += '<p><button type="button" class="btn ghost" id="pfReset">Restore defaults</button></p>' +
    '<p class="hint">Settings are separate from your progress: <a href="#backup">Progress and backup</a> does not change them.</p></div></div>';
  main.innerHTML = h;
  wireAppBox(main);
  $$('.prefs input[type=radio]').forEach(function (inp) {
    inp.addEventListener('change', function () {
      var k = inp.name.slice(3);
      P[k] = inp.value; savePrefs(); applyPrefs();
      $$('.prefs input[name="pf-' + k + '"]').forEach(function (o) { o.parentNode.classList.toggle('on', o.checked); });
    });
  });
  $('#pfReset').addEventListener('click', function () { P = {}; savePrefs(); applyPrefs(); viewSettings(); toast('Settings restored to defaults'); });
  setTitle('Settings'); after('settings');
}
window.addEventListener('storage', function (e) { if (e.key === PKEY) { try { P = JSON.parse(e.newValue || '{}') || {}; } catch (x) { P = {}; } applyPrefs(); } });

/*@ENV@*/

/* ---------------- search ---------------- */
var index = null;
function buildIndex() {
  index = [];
  var txt = function (id) { var t = document.getElementById(id); return t ? t.content.textContent.replace(/\s+/g, ' ') : ''; };
  order.forEach(function (l) { if (l.avail) index.push({h: l.id, t: l.title, s: unitLabel(unitById[l.unit]) + ' · lesson', x: txt('t-' + l.id)}); else index.push({h: l.id, t: l.title, s: unitLabel(unitById[l.unit]) + ' · lesson (next update)', x: ''}); });
  D.units.forEach(function (u) { index.push({h: u.id, t: unitLabel(u) + ': ' + unitName(u), s: 'Module overview', x: txt('t-intro-' + u.id)}); });
  D.projects.forEach(function (p) { index.push({h: p.id, t: 'Project ' + pnum(p.id) + ': ' + p.title, s: 'Project', x: p.desc + ' ' + txt('t-proj-' + p.id)}); });
  D.labs.forEach(function (l) { index.push({h: 'lab-' + l.id, t: l.title, s: 'Lab', x: l.desc}); });
  D.glossary.forEach(function (g) { index.push({h: 'glossary/' + encodeURIComponent(g.t), t: g.t, s: 'Glossary', x: g.d.replace(/<[^>]+>/g, '')}); });
  (D.cheats || []).forEach(function (c) { index.push({h: c[0], t: c[1], s: 'Cheat sheet', x: txt('t-' + c[0])}); });
}
function runSearch(q) {
  var box = $('#qres');
  q = q.trim().toLowerCase();
  if (!q) { box.innerHTML = '<p class="none">Type to search ' + TOTAL + ' lessons, projects, labs and the glossary.</p>'; return; }
  if (!index) buildIndex();
  var terms = q.split(/\s+/).filter(Boolean);
  var res = [];
  index.forEach(function (e) {
    var tl = e.t.toLowerCase(), xl = e.x.toLowerCase(), sc = 0, ok = true;
    terms.forEach(function (t) { var inT = tl.indexOf(t) >= 0, n = 0, p = xl.indexOf(t); while (p >= 0 && n < 20) { n++; p = xl.indexOf(t, p + t.length); } if (!inT && !n) ok = false; sc += (inT ? 10 : 0) + n; });
    if (ok) res.push({e: e, sc: sc});
  });
  res.sort(function (a, b) { return b.sc - a.sc; });
  res = res.slice(0, 25);
  if (!res.length) { box.innerHTML = '<p class="none">Nothing found for “' + esc(q) + '”.</p>'; return; }
  var mark = function (s) { var out = esc(s); terms.forEach(function (t) { out = out.replace(new RegExp('(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi'), '<mark>$1</mark>'); }); return out; };
  box.innerHTML = res.map(function (r, i) {
    var e = r.e, xl = e.x.toLowerCase(), p = xl.indexOf(terms[0]), sn = '';
    if (p >= 0) { var a = Math.max(0, p - 60); sn = (a ? '…' : '') + e.x.slice(a, p + 110) + '…'; }
    return '<a href="#' + e.h + '" class="' + (i === 0 ? 'sel' : '') + '"><small>' + esc(e.s) + '</small>' + mark(e.t) + (sn ? '<span class="sn">' + mark(sn) + '</span>' : '') + '</a>';
  }).join('');
}
function openSearch() { $('#search').hidden = false; var q = $('#q'); q.value = ''; runSearch(''); setTimeout(function () { q.focus(); }, 10); }
function closeSearch() { $('#search').hidden = true; }
$('#searchBtn').addEventListener('click', openSearch);
$('#qClose').addEventListener('click', closeSearch);
$('#search').addEventListener('click', function (e) { if (e.target.id === 'search') closeSearch(); if (e.target.closest && e.target.closest('.search-res a')) closeSearch(); });
$('#q').addEventListener('input', function (e) { runSearch(e.target.value); });
$('#q').addEventListener('keydown', function (e) { if (e.key === 'Enter') { var a = $('#qres a'); if (a) { location.hash = a.getAttribute('href').slice(1); closeSearch(); } } });
document.addEventListener('keydown', function (e) {
  var tag = (e.target && e.target.tagName) || '';
  if (e.key === 'Escape') { if (!$('#search').hidden) closeSearch(); else closeSide(); }
  else if (e.key === '/' && tag !== 'INPUT' && tag !== 'TEXTAREA' && tag !== 'SELECT' && $('#search').hidden) { e.preventDefault(); openSearch(); }
});

/* ---------------- router & boot ---------------- */
var lastRoute = null;
function route() {
  var h = decodeURIComponent((location.hash || '').slice(1));
  cleanupLabs(); closeSide();
  lastRoute = h;
  if (!h || h === 'home') return viewHome();
  if (lessonById[h]) return viewLesson(h);
  if (unitById[h]) return viewUnit(h);
  if (projById[h]) return viewProject(h);
  if (/^p\d\d\/code$/.test(h) && projById[h.slice(0, 3)] && projReady[h.slice(0, 3)]) return viewWorkspace(h.slice(0, 3));
  if (h === 'play') return viewPlay();
  if (h === 'notes') return viewNotes();
  if (h.indexOf('lab-') === 0 && labById[h.slice(4)]) return viewLab(h.slice(4));
  if (h === 'labs') return viewLabs();
  if (h === 'review') return viewReview();
  if (h === 'projects') return viewProjects();
  if (h === 'glossary') return viewGlossary();
  if (h === 'cheats') return viewCheats();
  if (/^cs-[a-z0-9-]+$/.test(h) && (D.cheats || []).some(function (c) { return c[0] === h; })) return viewCheats(h);
  if (h.indexOf('glossary/') === 0) return viewGlossary(h.slice(9));
  if (h === 'backup') return viewBackup();
  if (h === 'settings') return viewSettings();
  if (h === 'plan') return viewPlan();
  viewHome();
}
window.addEventListener('hashchange', route);
window.addEventListener('storage', function (e) { if (e.key === KEY) { try { S = Object.assign(blank(), JSON.parse(e.newValue || '{}')); } catch (x) { /* ignore */ } } });
function start(data) {
  if (data && data.route && !location.hash) { try { history.replaceState(null, '', '#' + data.route); } catch (e) { /* ignore */ } }
  route();
}
var hot = window.claude && window.claude.hot;
if (hot && hot.snapshot) { try { hot.snapshot(function () { return {route: lastRoute || ''}; }); } catch (e) { /* ignore */ } }
if (hot && hot.ready) hot.ready(start); else start((hot && hot.data) || {});
window.__course = {state: function () { return S; }, route: route};
})();
