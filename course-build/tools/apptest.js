// End-to-end test of the installable app (out/site), served over HTTP like GitHub Pages.
// Checks: installability (no errors from Chrome), service worker, Python in lessons, playground,
// project workspace (tests, demo, solution), offline reload and offline Python, no console errors.
// Usage: node tools/apptest.js [--shots DIR] [--project p01] [--all-projects]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const SITE = path.join(__dirname, '..', 'out', 'site');
const PORT = 8765 + Math.floor(Math.random() * 200);
const URL0 = `http://127.0.0.1:${PORT}/`;
const args = process.argv.slice(2);
const shotDir = args.includes('--shots') ? args[args.indexOf('--shots') + 1] : null;
const onlyProject = args.includes('--project') ? args[args.indexOf('--project') + 1] : null;
const allProjects = args.includes('--all-projects') || !!onlyProject;
let failures = 0;
const ok = (cond, msg) => { console.log((cond ? '  [ok]   ' : '  [FAIL] ') + msg); if (!cond) failures++; };

(async () => {
  const srv = spawn('python3', ['-m', 'http.server', String(PORT), '--bind', '127.0.0.1'], { cwd: SITE, stdio: 'ignore' });
  await new Promise(r => setTimeout(r, 900));
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  try {
    await page.goto(URL0);
    await page.waitForSelector('.hero');
    // installability
    const cdp = await ctx.newCDPSession(page);
    await page.waitForFunction(() => navigator.serviceWorker && navigator.serviceWorker.controller !== undefined);
    await page.evaluate(() => navigator.serviceWorker.ready);
    const inst = await cdp.send('Page.getInstallabilityErrors');
    ok(inst.installabilityErrors.length === 0, 'installable: ' + (inst.installabilityErrors.map(e => e.errorId).join(', ') || 'no errors'));
    const man = await cdp.send('Page.getAppManifest');
    ok(man.errors.length === 0, 'manifest parses cleanly' + (man.errors.length ? ': ' + JSON.stringify(man.errors) : ''));

    // a lesson snippet
    await page.goto(URL0 + '#m01-l1');
    await page.waitForSelector('.snipbar .run');
    const t0 = Date.now();
    await page.click('.snipbar .run');
    await page.waitForSelector('.snipout:not([hidden]) .match:not(:empty)', { timeout: 60000 });
    const match = await page.textContent('.snipout .match');
    ok(/same as the book/.test(match), `lesson snippet runs and matches the book (${((Date.now() - t0) / 1000).toFixed(1)} s incl. Python start): "${match}"`);
    // later snippet that depends on earlier ones (runs earlier blocks first)
    const nRun = await page.$$eval('.snipbar .run', b => b.length);
    if (nRun > 2) {
      await page.click('[data-k] >> nth=0').catch(() => {});
      const btns = await page.$$('.snipbar .run');
      await btns[nRun - 1].click();
      await page.waitForFunction(n => document.querySelectorAll('.snipout:not([hidden])').length >= n, nRun, { timeout: 60000 });
      const allMatch = await page.$$eval('.snipout .match', els => els.map(e => e.textContent));
      ok(allMatch.every(t => /same as the book|\d s|^$/.test(t)), 'running the last block first runs the earlier blocks: ' + allMatch.join(' | '));
    }
    // edit a snippet
    await page.click('.snipbar .edit');
    await page.waitForSelector('.snip-ed .cm-content');
    await page.click('.snip-ed .cm-content');
    await page.keyboard.press('Control+End');
    await page.keyboard.type('\nprint("edited", 6 * 7)');
    await page.click('.snipbar .run');
    await page.waitForFunction(() => /edited 42/.test(document.querySelector('.snipout .cons').textContent), null, { timeout: 30000 });
    ok(true, 'edited snippet runs with the change');
    if (shotDir) await page.screenshot({ path: path.join(shotDir, 'app-lesson.png') });

    // playground
    await page.goto(URL0 + '#play');
    await page.waitForSelector('#pfEd .cm-content');
    await page.click('#pfRun');
    await page.waitForFunction(() => /finished/.test(document.querySelector('#pfOut').textContent), null, { timeout: 30000 });
    const pout = await page.textContent('#pfOut');
    ok(/sin\(30 deg\) = 0\.500/.test(pout), 'playground runs main.py');
    await page.fill('#pfRepl', '2 ** 10');
    await page.press('#pfRepl', 'Enter');
    await page.waitForFunction(() => /1024/.test(document.querySelector('#pfOut').textContent), null, { timeout: 20000 });
    ok(true, 'playground line box evaluates 2 ** 10 = 1024');
    if (shotDir) await page.screenshot({ path: path.join(shotDir, 'app-play.png') });

    // workspace
    const pids = allProjects ? await page.evaluate(() => (window.__course && null) || null) : null;
    await page.goto(URL0 + '#p01/code');
    await page.waitForSelector('#wsTest');
    await page.click('#wsTest');
    await page.waitForFunction(() => /Result:/.test(document.querySelector('#wsOut').textContent), null, { timeout: 60000 });
    const wout = await page.textContent('#wsOut');
    ok(/not started yet/.test(wout) && !/could not run/.test(wout), 'P01 starter: tests run and report "not started"');
    const tasks = await page.$$eval('.tasks li', l => l.length);
    ok(tasks > 0, `task checklist shows ${tasks} tasks`);
    // paste the solution into toolkit.py and test again
    const sol = await page.evaluate(() => fetch('projects.json').then(r => r.json()).then(j => j['p01_python_toolkit/solution/toolkit.py']));
    await page.evaluate(async (code) => {
      await new Promise((res) => { const r = indexedDB.open('brb', 1); r.onsuccess = () => { const t = r.result.transaction('kv', 'readwrite'); t.objectStore('kv').put(code, 'ws:p01/toolkit.py'); t.oncomplete = res; }; });
    }, sol);
    await page.reload();
    await page.waitForSelector('#wsTest');
    await page.click('#wsTest');
    await page.waitForFunction(() => /Result:/.test(document.querySelector('#wsOut').textContent), null, { timeout: 60000 });
    const passLines = await page.$$eval('.tasks li.ok', l => l.length);
    ok(passLines >= 1, `with the solution's toolkit.py, ${passLines} task(s) pass`);
    await page.click('#wsDemo');
    await page.waitForFunction(() => /demo finished|stopped with an error/.test(document.querySelector('#wsOut').textContent), null, { timeout: 60000 });
    const demoOut = await page.textContent('#wsOut');
    ok(/demo finished|stopped with an error/.test(demoOut), 'demo runs in the workspace');
    const rep = await page.$('.report iframe');
    if (rep) { if (shotDir) await page.screenshot({ path: path.join(shotDir, 'app-report.png') }); await page.click('.report .rclose'); }
    if (shotDir) await page.screenshot({ path: path.join(shotDir, 'app-workspace.png') });

    // Python saved for offline use?
    let cached = 0;
    for (let i = 0; i < 120 && cached < 5; i++) {
      cached = await page.evaluate(async () => { const c = await caches.open('brb-py-' + JSON.parse(document.getElementById('data').textContent).pyver); return (await c.keys()).length; });
      if (cached < 5) await page.waitForTimeout(1000);
    }
    ok(cached >= 5, `Python files are in the offline cache (${cached} of 5)`);
    const offTxt = await page.goto(URL0 + '#settings').then(() => page.waitForTimeout(500)).then(() => page.textContent('.offstat'));
    ok(/saved for offline use/.test(offTxt), 'Settings says: ' + offTxt);

    // offline
    await ctx.setOffline(true);
    await page.goto(URL0 + '#m01-l1');
    await page.waitForSelector('.snipbar .run', { timeout: 15000 });
    ok(true, 'app loads with the network off');
    await page.click('.snipbar .run');
    await page.waitForFunction(() => /Hello, robot!/.test((document.querySelector('.snipout .cons') || {}).textContent || ''), null, { timeout: 60000 });
    ok(true, 'Python runs with the network off');
    await page.goto(URL0 + '#p02/code');
    await page.waitForSelector('#wsTest', { timeout: 15000 });
    await page.click('#wsTest');
    await page.waitForFunction(() => /Result:/.test(document.querySelector('#wsOut').textContent), null, { timeout: 60000 });
    ok(true, 'project tests run with the network off');
    await ctx.setOffline(false);

    if (allProjects) {
      const dirs = (await page.evaluate(() => JSON.parse(document.getElementById('data').textContent).projReady)).filter(p => !onlyProject || p === onlyProject);
      for (const pid of dirs) {
        await page.goto(URL0 + '#' + pid + '/code');
        await page.waitForSelector('#wsTest');
        const res = await page.evaluate((pid) => new Promise((resolve) => {
          // run the reference solution's tests through the worker, same as the workspace does
          const D = JSON.parse(document.getElementById('data').textContent);
          const dir = D.projects.find(p => p.id === pid).dir;
          const w = new Worker('pyworker.js', { type: 'module' }); let out = '';
          w.onmessage = (e) => { const m = e.data; if (m.kind === 'out' || m.kind === 'err') out += m.text; if (m.kind === 'done' && m.id === 1) w.postMessage({ id: 2, op: 'tests', dir, solution: true }); if ((m.kind === 'done' || m.kind === 'fail') && m.id === 2) { w.terminate(); resolve(out); } if (m.kind === 'fail' && m.id === 1) resolve('init failed ' + m.error); };
          w.postMessage({ id: 1, op: 'init', base: location.href.replace(/[#?].*$/, '').replace(/[^/]*$/, '') });
        }), pid);
        ok(/All tasks pass/.test(res), `${pid} reference solution passes inside the app's Python`);
      }
    }
  } catch (e) {
    ok(false, 'exception: ' + e.message.split('\n')[0]);
    if (shotDir) await page.screenshot({ path: path.join(shotDir, 'app-error.png') }).catch(() => {});
  }
  const real = errors.filter(e => !/net::ERR_INTERNET_DISCONNECTED|Failed to load resource/.test(e));
  ok(real.length === 0, 'no console errors' + (real.length ? ':\n    ' + real.slice(0, 8).join('\n    ') : ''));
  await browser.close();
  srv.kill();
  console.log(failures ? `\nApp test: ${failures} failure(s)` : '\nApp test: all checks passed');
  process.exit(failures ? 1 : 0);
})();
