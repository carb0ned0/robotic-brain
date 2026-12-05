/* Lab "search" (Module 13, Lesson 2): keyword search (BM25) against vector search (hashed letter trigrams)
   over the 24 sections of the RB-7 manual, and their reciprocal rank fusion.
   Type a question or pick an example; click a result to read the section with matched words marked. */
(function () {
'use strict';
var K = window.LABS._kit;

var MANUAL = [{"title":"RB-7 overview","text":"The RB-7 is an autonomous warehouse rover that moves boxes, crates and bins between shelves and loading docks. It drives on two powered wheels with a rear caster and carries loads on a lifting deck. It navigates with a 2-D lidar, wheel odometry and a forward camera, and receives jobs from the fleet server over Wi-Fi. One RB-7 can complete about 40 transport jobs per hour in a typical aisle layout."},
  {"title":"Technical specifications","text":"The rover weighs 68 kg without a load. The maximum payload is 120 kg, evenly spread on the deck. The deck lifts loads up to 15 cm in 4 seconds. Top speed is 1.5 m/s in open areas. The footprint is 80 cm by 60 cm and the turning radius is zero, because the rover can turn on the spot. Operating temperature is 0 to 40 degrees Celsius."},
  {"title":"Battery","text":"The RB-7 uses a 48 V lithium iron phosphate battery with a capacity of 40 Ah. A full charge gives about 8 hours of typical work. The rover returns to its charger automatically when the charge falls below 20 percent. Never store a battery below 10 percent charge for more than a week, because deep discharge damages the cells. The battery lasts about 3,000 full charge cycles."},
  {"title":"Charging","text":"Charging from 20 to 100 percent takes 90 minutes on the standard dock charger. The fast charger reaches 80 percent in 40 minutes but should be used at most twice per day to protect the battery. The status light pulses green while charging and stays solid green when the battery is full. Do not charge the battery below 5 degrees Celsius."},
  {"title":"Speed limits","text":"Speed is limited to 1.5 m/s in open areas, 0.8 m/s in aisles and 0.3 m/s within 2 metres of a person. When the rover carries more than 80 kg, all speed limits are reduced by one third. Speed limits are enforced by the safety controller and cannot be raised by fleet software."},
  {"title":"Safety fields","text":"A certified safety lidar watches two fields around the rover. If an obstacle enters the warning field, about 1.5 metres ahead at full speed, the rover slows down. If an obstacle enters the protective field, about 0.5 metres ahead, the rover stops within 0.3 seconds. The fields grow with speed. The safety lidar works independently of the navigation software."},
  {"title":"Emergency stop","text":"Each RB-7 has two red emergency stop buttons, one on each side. Pressing either button cuts power to the wheel motors and the lift immediately. To restart, twist the button to release it, check the area, then press the blue reset button for 2 seconds. Every emergency stop is logged with a time stamp and sent to the fleet server."},
  {"title":"Working near people","text":"Staff must wear a high-visibility vest in rover areas. Never stand on the deck or ride the rover. Do not walk directly in front of a moving rover; it will stop, but repeated stops slow the whole fleet. When you need to work in an aisle, use the fleet app to block the aisle first."},
  {"title":"Lifting deck","text":"The lifting deck raises a load by up to 15 cm so the rover can carry shelving units and pallets on legs. Loads must be centred within 10 cm of the middle of the deck. The deck will refuse to lift if its load sensors measure more than 120 kg or an off-centre load. Keep hands and feet away from the deck edges while it moves."},
  {"title":"Navigation and maps","text":"The RB-7 localizes on a stored occupancy map with a particle filter that fuses lidar scans and wheel odometry. Routes are planned on the map with A* and followed with pure pursuit. If the map changes a lot, for example after shelves are moved, an operator must record a new map with the mapping tool. Localization confidence below 60 percent makes the rover stop and ask for help."},
  {"title":"Docking at stations","text":"Charging docks and loading docks carry reflective markers. The rover aligns with a dock using its camera and the markers, and docks with a final accuracy of 1 cm. Keep at least 1 metre clear in front of every dock. A blocked dock is reported to the fleet server after 30 seconds."},
  {"title":"Fleet server and jobs","text":"The fleet server assigns jobs, manages traffic at crossings and keeps rovers out of blocked aisles. A job has a pickup location, a drop-off location and a priority from 1 (urgent) to 5. If a rover loses Wi-Fi for more than 10 seconds it finishes its current move, stops at the next safe spot and waits for the connection to return."},
  {"title":"Status lights","text":"Solid blue means idle and ready. Moving blue means driving a job. Pulsing green means charging and solid green means fully charged. A yellow light means the rover needs attention, for example a blocked path or low localization confidence. Flashing red means a fault or an emergency stop."},
  {"title":"Error codes E01 to E06","text":"E01: emergency stop pressed. Release the button and press reset. E02: protective field blocked for more than 60 seconds. Clear the path. E03: localization lost. Push the rover to a known marker or reload the map. E04: battery temperature too high. Let the rover cool for 30 minutes in a shaded area. E05: wheel motor overcurrent, often caused by debris in a wheel. Switch off and clean the wheels. E06: lift overload. Remove part of the load."},
  {"title":"Error codes E07 to E12","text":"E07: lidar window dirty. Clean it with a soft dry cloth. E08: camera blocked or dirty. E09: Wi-Fi lost for more than 2 minutes. E10: charger contact fault. Clean the charging contacts on the rover and the dock. E11: software watchdog reset; report it if it happens more than once a day. E12: safety controller fault. Do not use the rover; call service."},
  {"title":"Maintenance schedule","text":"Daily: wipe the lidar window and the camera, and check the emergency stop buttons. Weekly: clean the wheels and the caster, and check the charging contacts. Every 3 months: replace the wheel treads if worn below 3 mm and test the safety fields with the test target. Every year: a certified technician inspects the safety system and the battery."},
  {"title":"Wheels and treads","text":"The drive wheels have replaceable polyurethane treads, 20 mm thick when new. Replace treads when they wear below 3 mm, or if they are cut or flat-spotted. Worn treads make odometry less accurate and lengthen stopping distance. Always replace both treads together."},
  {"title":"Cleaning","text":"Switch the rover off before cleaning. Use a damp cloth on the body and a soft dry cloth on the lidar window and camera lens. Never use a pressure washer or solvents. The rover has an IP rating of IP54: protected against dust and splashing water, but not against jets of water."},
  {"title":"Storage and transport","text":"To store the rover for more than a month, charge the battery to between 50 and 60 percent and switch it off with the main switch. Store it between 5 and 25 degrees Celsius. Recharge stored rovers to 50 percent every 3 months. Lift the rover only at the four marked lifting points."},
  {"title":"Software updates","text":"Software updates are installed by the fleet server overnight while the rover is charging. An update takes about 15 minutes and never starts below 50 percent charge. After an update, the rover runs a self-test before accepting jobs. The safety controller firmware can only be updated by service staff."},
  {"title":"Allowed loads","text":"The RB-7 may carry boxes, crates, bins and shelving units up to 120 kg. Loads must not hang more than 10 cm over the edge of the deck and must not be taller than 1.8 metres. Liquids must be in closed containers. Hazardous goods may only be carried if the site safety officer approves it."},
  {"title":"Network requirements","text":"The rover needs Wi-Fi coverage of at least -70 dBm in every area where it drives. It uses the 5 GHz band and roams between access points. Each rover needs about 2 Mbit/s for normal operation and up to 20 Mbit/s while sending camera images for remote help."},
  {"title":"Remote help","text":"When the rover is stuck it can ask a remote operator for help. The operator sees the camera image and the map and can approve a new route or drive the rover slowly by joystick at up to 0.3 m/s. Remote driving always keeps the safety fields active."},
  {"title":"Commissioning a new site","text":"Commissioning takes about two days per 10,000 square metres. Steps: survey the Wi-Fi, record the map, place the dock markers, define aisles and speed zones in the fleet app, test the safety fields, and run 50 test jobs without an operator stepping in before going live."}];
var STOP = {};
('a an the of to in on for and or is are be by at it its this that with as from what which how do ' +
 'does i my can when should').split(' ').forEach(function (w) { STOP[w] = 1; });
var EXAMPLES = [
  ['Error code', 'What does error E05 mean?'],
  ['Typos', 'batery temprature too high'],
  ['Synonym', 'How heavy is the rover?'],
  ['Plain', 'how do I clean the lidar'],
  ['Vague', 'it keeps stopping near people']
];

function tokenize(text) {
  var m = String(text).toLowerCase().match(/[a-z0-9]+(?:[.\-][a-z0-9]+)*/g) || [];
  return m.filter(function (w) { return !STOP[w]; });
}

window.LABS.search = {mount: function (root, meta) {
  K.head(root, (meta && meta.title) || 'Keyword, vector and hybrid search', 'Interactive lab');

  var inp = K.el('input', 'labtext');
  inp.type = 'text'; inp.value = EXAMPLES[0][1]; inp.spellcheck = false;
  inp.setAttribute('aria-label', 'Search query');
  root.appendChild(inp);
  var ctl = K.controls(root);
  var row = K.row(ctl);
  EXAMPLES.forEach(function (e) { K.button(row, e[0], function () { inp.value = e[1]; sel = null; run(); }); });
  var bS = K.slider(ctl, {label: 'BM25 length penalty b', min: 0, max: 1, step: 0.05, value: 0.75}, function () { rebuild(); run(); });
  var kS = K.slider(ctl, {label: 'BM25 saturation k₁', min: 0.2, max: 3, step: 0.1, value: 1.5, fmt: function (x) { return K.fmt(x, 1); }}, function () { rebuild(); run(); });
  var dim = 512;
  K.select(ctl, 'Vector slots', [['64', '64 (many hash collisions)'], ['512', '512'], ['4096', '4096']], '512',
    function (x) { dim = +x; rebuild(); run(); });

  var read = K.readout(root);
  var cols = K.el('div', 'srch'); root.appendChild(cols);
  var detail = K.el('div', 'srchdoc'); root.appendChild(detail);
  var note = K.el('div', 'labnote'); root.appendChild(note);

  /* ---------- indexes ---------- */
  var docs = MANUAL.map(function (s) { return tokenize(s.title + '. ' + s.text); });
  var N = docs.length, avgdl = 0, df = {}, tf = [], vecs = [];
  docs.forEach(function (d) {
    avgdl += d.length / N;
    var t = {};
    d.forEach(function (w) { t[w] = (t[w] || 0) + 1; });
    tf.push(t);
    Object.keys(t).forEach(function (w) { df[w] = (df[w] || 0) + 1; });
  });
  function idf(w) { var n = df[w] || 0; return Math.log(1 + (N - n + 0.5) / (n + 0.5)); }
  function hash(g) { var h = 0; for (var i = 0; i < g.length; i++) h = (h * 31 + g.charCodeAt(i)) % 1000003; return h; }
  function embed(text) {
    var v = new Float64Array(dim), n = 0;
    tokenize(text).forEach(function (w) {
      var g = '#' + w + '#';
      for (var i = 0; i + 3 <= g.length; i++) v[hash(g.slice(i, i + 3)) % dim] += 1;
    });
    for (var j = 0; j < dim; j++) n += v[j] * v[j];
    n = Math.sqrt(n) || 1;
    for (j = 0; j < dim; j++) v[j] /= n;
    return v;
  }
  function rebuild() { vecs = MANUAL.map(function (s) { return embed(s.title + '. ' + s.text); }); }
  rebuild();

  function bm25(q) {
    var k1 = kS.get(), b = bS.get(), qt = tokenize(q);
    return tf.map(function (t, i) {
      var s = 0;
      qt.forEach(function (w) {
        var f = t[w] || 0;
        if (f) s += idf(w) * f * (k1 + 1) / (f + k1 * (1 - b + b * docs[i].length / avgdl));
      });
      return s;
    });
  }
  function cosines(q) {
    var qv = embed(q);
    return vecs.map(function (v) { var s = 0; for (var j = 0; j < dim; j++) s += v[j] * qv[j]; return s; });
  }
  function order(scores) {
    return scores.map(function (s, i) { return i; }).sort(function (a, b) { return scores[b] - scores[a] || a - b; });
  }

  /* ---------- render ---------- */
  var sel = null, last = null;
  function list(title, ranking, score, fmt, cls) {
    var box = K.el('div', 'srchcol ' + cls);
    box.appendChild(K.el('div', 'srchh', K.esc(title)));
    var top = score(ranking[0]) || 1;
    var shown = 0;
    ranking.slice(0, 5).forEach(function (i, r) {
      var s = score(i);
      if (s <= 0 && cls === 'c0') return;
      shown++;
      var it = K.el('button', 'srchit' + (sel === i ? ' on' : '') + (s <= 0 ? ' zero' : ''));
      it.type = 'button';
      it.innerHTML = '<span class="rk">' + (r + 1) + '</span><span class="tt">' + K.esc(MANUAL[i].title) + '</span>' +
        '<span class="sc">' + fmt(s) + '</span><span class="bar"><i style="width:' + Math.max(0, Math.min(100, 100 * s / top)).toFixed(1) + '%"></i></span>';
      it.addEventListener('click', function () { sel = sel === i ? null : i; draw(); });
      box.appendChild(it);
    });
    if (!shown) box.appendChild(K.el('div', 'labnote', 'No section contains any of the query words.'));
    else if (shown < 5) box.appendChild(K.el('div', 'labnote', 'No other section contains a query word.'));
    return box;
  }
  function run() {
    var q = inp.value, sb = bm25(q), sv = cosines(q);
    var rb = order(sb), rv = order(sv), fused = {};
    // a real keyword index only returns sections that contain a query word, so only those take part in fusion
    var rbHit = rb.filter(function (i) { return sb[i] > 0; });
    [rbHit, rv].forEach(function (r) { r.forEach(function (d, p) { fused[d] = (fused[d] || 0) + 1 / (60 + p + 1); }); });
    var rf = order(MANUAL.map(function (s, i) { return fused[i] || 0; }));
    last = {q: q, sb: sb, sv: sv, rb: rb, rv: rv, rf: rf, fused: fused};
    draw();
  }
  function draw() {
    var L = last, qt = tokenize(L.q);
    read.innerHTML = qt.length ? qt.map(function (w) {
      return '<span><b>' + K.esc(w) + '</b> ' + (df[w] ? 'in ' + df[w] + ' of ' + N + ', idf ' + K.fmt(idf(w), 2) : 'in no section') + '</span>';
    }).join('') : '<span>Type a question: every word is lower-cased and common words such as "the" and "how" are dropped.</span>';
    cols.innerHTML = '';
    cols.appendChild(list('Keywords (BM25)', L.rb, function (i) { return L.sb[i]; }, function (s) { return K.fmt(s, 2); }, 'c0'));
    cols.appendChild(list('Vectors (trigrams, cosine)', L.rv, function (i) { return L.sv[i]; }, function (s) { return K.fmt(s, 2); }, 'c1'));
    cols.appendChild(list('Hybrid (RRF, k = 60)', L.rf, function (i) { return L.fused[i]; }, function (s) { return K.fmt(s, 4); }, 'c2'));

    if (sel === null) {
      detail.innerHTML = '';
      var agree = L.rb[0] === L.rv[0];
      var noKw = L.sb[L.rb[0]] <= 0;
      note.innerHTML = noKw ? 'No query word appears in the manual, so keyword search returns nothing and hybrid falls back on the vectors. ' +
        'Letter trigrams still find sections with similar spellings, but only spellings: they know nothing about meaning.'
        : agree ? 'Both methods put <b>' + K.esc(MANUAL[L.rb[0]].title) + '</b> first. Look further down the lists to see where they differ. Click a result to read the section.'
        : 'The methods disagree on first place: BM25 picks <b>' + K.esc(MANUAL[L.rb[0]].title) + '</b>, vectors pick <b>' +
          K.esc(MANUAL[L.rv[0]].title) + '</b>. Fusion puts <b>' + K.esc(MANUAL[L.rf[0]].title) + '</b> first. Click a result to read it.';
      return;
    }
    note.innerHTML = 'Bold words are exact keyword matches, the only thing BM25 sees. Ranks for this section: BM25 ' +
      (L.rb.indexOf(sel) + 1) + ', vectors ' + (L.rv.indexOf(sel) + 1) + ', hybrid ' + (L.rf.indexOf(sel) + 1) + ' of ' + N + '.';
    var set = {}; qt.forEach(function (w) { set[w] = 1; });
    var html = K.esc(MANUAL[sel].text).replace(/[A-Za-z0-9]+(?:[.\-][A-Za-z0-9]+)*/g, function (w) {
      return set[w.toLowerCase()] ? '<b>' + w + '</b>' : w;
    });
    detail.innerHTML = '<div class="srchh">' + K.esc(MANUAL[sel].title) + '</div><p>' + html + '</p>';
  }
  inp.addEventListener('input', function () { sel = null; run(); });
  run();
}};
})();
