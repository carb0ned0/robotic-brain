// Render out/print.html to a phone-sized PDF (110 x 195 mm) with page numbers and bookmarks.
// Usage: node tools/pdf.js [in.html] [out.pdf]
'use strict';
const { chromium } = require('playwright');
const path = require('path');

const IN = path.resolve(process.argv[2] || path.join(__dirname, '..', 'out', 'print.html'));
const OUT = path.resolve(process.argv[3] || path.join(__dirname, '..', 'out', 'course.pdf'));

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', r => { if (!/^(file|data|about):/.test(r.url())) errors.push('network request: ' + r.url()); });
  await page.goto('file://' + IN, { waitUntil: 'load' });
  await page.emulateMedia({ media: 'print' });
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({
    path: OUT,
    preferCSSPageSize: true,
    printBackground: true,
    outline: true,
    tagged: true,
    displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="width:100%;text-align:center;font:7px system-ui,-apple-system,Arial,sans-serif;color:#8a8279;padding-bottom:1mm"><span class="pageNumber"></span> / <span class="totalPages"></span></div>'
  });
  await browser.close();
  if (errors.length) { console.error(errors.join('\n')); process.exit(1); }
  console.log('Wrote ' + OUT);
  // Chrome sometimes repeats a bookmark title or drops a space in it: put the real heading text back.
  const fix = require('child_process').spawnSync('python3', [path.join(__dirname, 'fix_outline.py'), IN, OUT], { encoding: 'utf8' });
  console.log(fix.status === 0 ? fix.stdout.trim() : 'Bookmarks left as Chrome wrote them (needs python3 with pypdf): ' + (fix.stderr || '').trim().split('\n').pop());
})().catch(e => { console.error(e); process.exit(2); });
