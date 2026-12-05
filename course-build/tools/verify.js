// Verify course.html in an offline headless browser.
// Usage: node tools/verify.js [path/to/course.html] [--shots]
//   --shots   also save review screenshots (light and dark) to course-build/review/
// Exit code 0 when every check passes, 1 otherwise.
'use strict';
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const args = process.argv.slice(2);
const FILE = path.resolve(args.find(a => !a.startsWith('--')) || path.join(__dirname, '..', 'out', 'course.html'));
const URL = 'file://' + FILE;
const SHOTS = path.join(__dirname, '..', 'review');
const WANT_SHOTS = args.includes('--shots');

const results = [];
function check(name, ok, detail) {
  results.push({ name, ok: !!ok, detail: detail || '' });
  console.log((ok ? '  [PASS] ' : '  [FAIL] ') + name + (detail ? '  ' + detail : ''));
}

async function go(page, hash) {
  // Render a route synchronously, without depending on hashchange timing.
  await page.evaluate(h => { history.replaceState(null, '', '#' + h); window.__course.route(); }, hash);
}

async function overflowCulprits(page) {
  return page.evaluate(() => {
    const W = document.documentElement.clientWidth;
    const out = [];
    const scrollable = el => { for (let p = el.parentElement; p; p = p.parentElement) { const s = getComputedStyle(p); if (/(auto|scroll|hidden)/.test(s.overflowX) && p !== document.body && p !== document.documentElement) return true; } return false; };
    document.querySelectorAll('body *').forEach(el => {
      const r = el.getBoundingClientRect();
      if (r.width && r.right > W + 1 && !scrollable(el)) {
        const name = el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '');
        out.push(name + ' right=' + Math.round(r.right));
      }
    });
    return out.slice(0, 6);
  });
}

(async () => {
  if (!fs.existsSync(FILE)) { console.error('No such file: ' + FILE); process.exit(2); }
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 860 }, deviceScaleFactor: 1 });
  await context.setOffline(true);
  const external = [];
  const errors = [];
  await context.route('**/*', route => {
    const u = route.request().url();
    if (/^(file|data|blob|about):/.test(u)) return route.continue();
    external.push(u);
    return route.abort();
  });
  const page = await context.newPage();
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  page.on('request', r => { const u = r.url(); if (!/^(file|data|blob|about):/.test(u)) external.push(u); });

  console.log('Verifying ' + FILE);
  const t0 = Date.now();
  await page.goto(URL);
  await page.waitForSelector('#main .hero', { timeout: 10000 });
  check('home page renders', true);

  const D = await page.evaluate(() => JSON.parse(document.getElementById('data').textContent));
  const lessons = [];
  D.units.forEach(u => u.lessons.forEach(l => lessons.push(l.id)));
  const routes = ['home']
    .concat(D.units.map(u => u.id), lessons, ['projects'], D.projects.map(p => p.id), ['labs'],
      D.labs.map(l => 'lab-' + l.id), ['review', 'glossary', 'plan', 'backup']);

  // ---- every route at three widths: renders, no sideways scrolling ----
  const widths = [390, 720, 1280];
  let renderFails = [];
  const overflow = [];
  for (const w of widths) {
    await page.setViewportSize({ width: w, height: 860 });
    for (const r of routes) {
      await go(page, r);
      const info = await page.evaluate(() => ({
        len: document.getElementById('main').innerHTML.length,
        sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth
      }));
      if (info.len < 200) renderFails.push(w + 'px #' + r);
      if (info.sw > info.cw + 1) overflow.push({ w, r, by: info.sw - info.cw, culprits: await overflowCulprits(page) });
    }
  }
  check('all ' + routes.length + ' routes render at 390, 720 and 1280 px', renderFails.length === 0, renderFails.slice(0, 8).join(', '));
  check('no sideways scrolling on any route at any width', overflow.length === 0,
    overflow.slice(0, 6).map(o => o.w + 'px #' + o.r + ' by ' + o.by + 'px [' + o.culprits.join('; ') + ']').join(' | '));
  await page.setViewportSize({ width: 1280, height: 860 });

  // ---- lesson content ----
  const avail = Object.keys(D.avail);
  let lessonProblems = [];
  for (const lid of avail) {
    await go(page, lid);
    const r = await page.evaluate(() => ({
      body: (document.getElementById('lessonBody') || {}).textContent || '',
      quiz: document.querySelectorAll('#lessonBody .quiz .q').length,
      done: !!document.getElementById('doneBtn')
    }));
    if (r.body.length < 2000) lessonProblems.push(lid + ' short');
    if (D.avail[lid].q && r.quiz !== D.avail[lid].q) lessonProblems.push(lid + ' quiz ' + r.quiz);
    if (!r.done) lessonProblems.push(lid + ' no done button');
  }
  check(avail.length + ' available lessons have content, quizzes and a done button', lessonProblems.length === 0, lessonProblems.join(', '));
  const soon = lessons.filter(l => !D.avail[l]);
  if (soon.length) {
    await go(page, soon[0]);
    check('a lesson not yet written shows the "later update" notice', await page.locator('#main .notice').count() > 0);
  }

  // ---- math renders with real size ----
  let mathCount = 0, mathBad = [];
  for (const lid of avail) {
    await go(page, lid);
    const m = await page.evaluate(() => {
      const els = Array.from(document.querySelectorAll('#lessonBody math'));
      const bad = els.filter(e => { const r = e.getBoundingClientRect(); return !(r.width > 2 && r.height > 4); }).length;
      const fr = Array.from(document.querySelectorAll('#lessonBody mfrac')).filter(e => {
        const fs = parseFloat(getComputedStyle(e).fontSize); return e.getBoundingClientRect().height < 1.3 * fs; }).length;
      return { n: els.length, bad, fr };
    });
    mathCount += m.n;
    if (m.bad || m.fr) mathBad.push(lid + ' (' + m.bad + ' empty, ' + m.fr + ' flat fractions)');
  }
  check('math renders with real size (' + mathCount + ' formulas)', mathBad.length === 0, mathBad.join(', '));

  // ---- projects ----
  let projBad = [];
  for (const pid of D.projReady) {
    await go(page, pid);
    const n = await page.evaluate(() => ((document.getElementById('projBody') || {}).textContent || '').length);
    if (n < 500) projBad.push(pid);
  }
  check(D.projReady.length + ' project briefs render', projBad.length === 0, projBad.join(', '));

  // ---- labs mount, draw and animate ----
  for (const id of D.labsReady) {
    const before = errors.length;
    await go(page, 'lab-' + id);
    await page.waitForTimeout(150);
    const info = await page.evaluate(() => {
      const b = document.querySelector('#main .labbody');
      if (!b) return { ok: false, why: 'no lab body' };
      const soon = b.querySelector('.lab-soon');
      if (soon) return { ok: false, why: soon.textContent };
      const vis = Array.from(b.querySelectorAll('canvas,svg,.srch')).filter(e => { const r = e.getBoundingClientRect(); return r.width > 50 && r.height > 50; });
      return { ok: vis.length > 0, why: vis.length ? '' : 'no visible canvas, svg or results' };
    });
    const el = page.locator('#main .lab').first();
    const a = await el.screenshot();
    await page.waitForTimeout(700);
    const b = await el.screenshot();
    const animates = !a.equals(b);
    check('lab "' + id + '" mounts and draws' + (animates ? ' (animating)' : ' (static until used)'), info.ok && errors.length === before, info.why + (errors.length > before ? ' errors: ' + errors.slice(before).join(' | ') : ''));
  }
  if (!D.labsReady.length) {
    await go(page, 'lab-' + D.labs[0].id);
    check('labs not yet built show a placeholder', await page.locator('#main .lab-soon').count() === 1);
  }

  // ---- quiz answers persist across a reload ----
  const qlid = avail.find(l => D.avail[l].q);
  if (qlid) {
    await page.goto(URL + '#' + qlid); await page.waitForSelector('#lessonBody .quiz');
    await page.locator('#lessonBody .q[data-q="0"] .opt').first().click();
    const answered = await page.locator('#lessonBody .q[data-q="0"]').getAttribute('class');
    await page.reload(); await page.waitForSelector('#lessonBody .quiz');
    const after = await page.locator('#lessonBody .q[data-q="0"]').getAttribute('class');
    const why = await page.locator('#lessonBody .q[data-q="0"] .q-why').isVisible();
    check('quiz answer shows its explanation and survives a reload', /answered/.test(answered) && /answered/.test(after) && why);
    const score = await page.locator('#lessonBody .quiz-score').textContent();
    check('quiz score updates', /of \d+ correct/.test(score), score);
  }

  // ---- notes persist ----
  await page.fill('#notes', 'Ask about odometry drift');
  await page.waitForTimeout(600);
  await page.reload(); await page.waitForSelector('#notes');
  check('lesson notes are saved', (await page.inputValue('#notes')) === 'Ask about odometry drift');

  // ---- mark complete, then review flashcards ----
  await page.click('#doneBtn');
  const st1 = await page.evaluate(() => window.__course.state());
  const deck = Object.keys(st1.cards).length;
  check('marking a lesson complete records it and adds its flashcards', st1.done[qlid] && deck === D.avail[qlid].c, deck + ' cards');
  const meter = await page.locator('#topMeter .txt').textContent();
  check('progress meter updates', /^1 \/ \d+ lessons$/.test(meter.trim()), meter);
  await go(page, 'review');
  await page.waitForSelector('#rvCard .fcard');
  await page.click('#flip');
  await page.waitForSelector('#rvCard .fb');
  await page.click('#rvCard [data-g="1"]');
  const st2 = await page.evaluate(() => window.__course.state());
  const graded = Object.values(st2.cards).filter(c => c.b === 1);
  const tomorrow = await page.evaluate(() => { const d = new Date(); d.setDate(d.getDate() + 1); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); });
  check('flashcard review: flip, grade "Got it", card moves to tomorrow', graded.length === 1 && graded[0].due === tomorrow, JSON.stringify(graded[0] || {}));
  const left = await page.locator('#rvCard .fm span').nth(1).textContent().catch(() => '');
  check('review moves on to the next card', /left/.test(left) || deck === 1, left);

  // ---- search ----
  await go(page, 'home');
  await page.click('#searchBtn');
  await page.fill('#q', 'moving average');
  const hits = await page.locator('#qres a').count();
  check('search finds results for "moving average"', hits > 0, hits + ' results');
  const firstHref = await page.locator('#qres a').first().getAttribute('href');
  await page.press('#q', 'Enter');
  await page.waitForTimeout(100);
  const hashNow = await page.evaluate(() => location.hash);
  check('Enter opens the top search result and closes search', hashNow === firstHref && await page.locator('#search').isHidden(), hashNow);
  await page.keyboard.press('/');
  check('"/" opens search, Escape closes it', await page.locator('#search').isVisible() && (await page.keyboard.press('Escape'), await page.locator('#search').isHidden()));

  // ---- robot schematic ----
  await go(page, 'home');
  await page.locator('.robot .part[data-u="m01"]').first().click();
  await page.waitForTimeout(100);
  check('clicking a robot part opens its module', (await page.evaluate(() => location.hash)) === '#m01');
  await go(page, 'home');
  const partClass = await page.locator('.robot .part[data-u="m01"]').first().getAttribute('class');
  check('robot part shows progress (in progress after one lesson)', /\bs1\b/.test(partClass), partClass);

  // ---- backup export, erase, restore ----
  await go(page, 'backup');
  const code = await page.inputValue('#bk');
  const before = JSON.stringify(await page.evaluate(() => { const s = window.__course.state(); return [s.done, s.quiz, s.cards, s.notes]; }));
  await page.click('#reset'); await page.click('#resetYes');
  const erased = await page.evaluate(() => Object.keys(window.__course.state().done).length);
  await page.fill('#rs', code); await page.click('#rsGo');
  const afterR = JSON.stringify(await page.evaluate(() => { const s = window.__course.state(); return [s.done, s.quiz, s.cards, s.notes]; }));
  check('backup code: erase then restore brings everything back', erased === 0 && afterR === before && code.length > 20);
  await page.fill('#rs', 'not a real code'); await page.click('#rsGo');
  check('a bad backup code shows an error and changes nothing', /did not work/.test(await page.locator('#rsMsg').textContent()) &&
    JSON.stringify(await page.evaluate(() => { const s = window.__course.state(); return [s.done, s.quiz, s.cards, s.notes]; })) === before);

  // ---- phone drawer ----
  await page.setViewportSize({ width: 390, height: 800 });
  await go(page, 'home');
  await page.click('#menuBtn');
  await page.waitForTimeout(350);
  const drawerOpen = await page.evaluate(() => { const r = document.getElementById('side').getBoundingClientRect(); return r.left >= -1 && r.width > 200; });
  await page.click('#scrim', { position: { x: 380, y: 400 } });
  await page.waitForTimeout(350);
  const drawerClosed = await page.evaluate(() => document.getElementById('side').getBoundingClientRect().right <= 1);
  check('phone menu drawer opens and closes', drawerOpen && drawerClosed);
  await page.setViewportSize({ width: 1280, height: 860 });

  // ---- storage blocked: page still works ----
  const ctx2 = await browser.newContext();
  await ctx2.addInitScript(() => { Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } }); });
  const p2 = await ctx2.newPage();
  const errs2 = [];
  p2.on('pageerror', e => errs2.push(e.message));
  await p2.goto(URL + '#' + (avail[0] || 'home'));
  await p2.waitForTimeout(300);
  check('page still works when browser storage is blocked', errs2.length === 0 && (await p2.locator('#main').innerHTML()).length > 500, errs2.join(' | '));
  await ctx2.close();

  // ---- screenshots for a human look ----
  if (WANT_SHOTS) {
    fs.mkdirSync(SHOTS, { recursive: true });
    const shot = async (name, hash, w, scheme, full) => {
      await page.emulateMedia({ colorScheme: scheme });
      await page.setViewportSize({ width: w, height: w < 500 ? 844 : 900 });
      await go(page, hash);
      await page.waitForTimeout(250);
      await page.screenshot({ path: path.join(SHOTS, name + '.png'), fullPage: !!full });
    };
    const firstLab = D.labsReady[0];
    await shot('home-light', 'home', 1280, 'light');
    await shot('home-dark', 'home', 1280, 'dark');
    await shot('home-phone', 'home', 390, 'light');
    await shot('lesson-light', avail[0], 1280, 'light');
    await shot('lesson-dark', avail[0], 1280, 'dark');
    await shot('lesson-phone', avail[0], 390, 'light');
    await shot('unit-light', D.units[0].id, 1280, 'light');
    if (D.projReady.length) await shot('project-light', D.projReady[0], 1280, 'light');
    await shot('review-dark', 'review', 1280, 'dark');
    if (firstLab) { await shot('lab-light', 'lab-' + firstLab, 1280, 'light'); await shot('lab-dark', 'lab-' + firstLab, 1280, 'dark'); }
    // a quiz, scrolled into view
    if (qlid) {
      await page.emulateMedia({ colorScheme: 'light' }); await page.setViewportSize({ width: 1280, height: 900 }); await go(page, qlid);
      await page.locator('#lessonBody .quiz').scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(SHOTS, 'quiz-light.png') });
    }
    console.log('  Screenshots saved to ' + SHOTS);
  }

  check('no console errors or page errors', errors.length === 0, errors.slice(0, 5).join(' | '));
  check('no network requests (fully offline)', external.length === 0, external.slice(0, 5).join(', '));
  await browser.close();
  const failed = results.filter(r => !r.ok);
  console.log('\n' + (results.length - failed.length) + ' of ' + results.length + ' checks passed in ' + ((Date.now() - t0) / 1000).toFixed(1) + ' s.');
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
