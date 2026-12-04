// Takes the two screenshots the web app manifest shows in the install sheet (icons/png/screen-*.png).
// Usage: node tools/screens.js   (after python3 build.py)
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const SITE = path.join(__dirname, '..', 'out', 'site');
const OUT = path.join(__dirname, '..', 'icons', 'png');
(async () => {
  const srv = spawn('python3', ['-m', 'http.server', '8913', '--bind', '127.0.0.1'], { cwd: SITE, stdio: 'ignore' });
  await new Promise(r => setTimeout(r, 800));
  const b = await chromium.launch();
  const phone = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  let p = await phone.newPage();
  await p.goto('http://127.0.0.1:8913/#m01-l1');
  await p.waitForSelector('.snipbar .run');
  await p.evaluate(() => document.querySelector('.snipbar').previousElementSibling.scrollIntoView({ block: 'start' }));
  await p.evaluate(() => window.scrollBy(0, -80));
  await p.click('.snipbar .run');
  await p.waitForSelector('.snipout .match:not(:empty)', { timeout: 60000 });
  await p.screenshot({ path: path.join(OUT, 'screen-narrow.png') });
  const wide = await b.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 });
  p = await wide.newPage();
  await p.goto('http://127.0.0.1:8913/#p02/code');
  await p.waitForSelector('#wsTest');
  await p.click('#wsTest');
  await p.waitForFunction(() => /Result:/.test(document.querySelector('#wsOut').textContent), null, { timeout: 60000 });
  await p.waitForTimeout(3000);
  await p.screenshot({ path: path.join(OUT, 'screen-wide.png') });
  await b.close(); srv.kill();
  console.log('screens written to', OUT);
})();
