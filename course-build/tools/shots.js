// Screenshots of every ready lab for the PDF edition: shots/<id>.png
// Usage: node tools/shots.js [out/course.html]
// Each lab can get a little setup first (a slider, a button) so the still picture shows something worth seeing.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const IN = path.resolve(process.argv[2] || path.join(ROOT, 'out', 'course.html'));
const OUT = path.join(ROOT, 'shots');

async function setSlider(page, label, value) {
  await page.evaluate(([label, value]) => {
    const l = [...document.querySelectorAll('.labctl label')].find(x => x.textContent.trim().startsWith(label));
    if (!l) throw new Error('no slider ' + label);
    const inp = l.querySelector('input');
    inp.value = value;
    inp.dispatchEvent(new Event('input', { bubbles: true }));
  }, [label, String(value)]);
}
async function setSelect(page, label, value) {
  await page.evaluate(([label, value]) => {
    const l = [...document.querySelectorAll('.labctl label')].find(x => x.textContent.trim().startsWith(label));
    if (!l) throw new Error('no select ' + label);
    const s = l.querySelector('select');
    s.value = value;
    s.dispatchEvent(new Event('change', { bubbles: true }));
  }, [label, String(value)]);
}
const click = (page, text) => page.click(`.labctl button:text-is("${text}")`);

const SETUP = {
  frames: async (p) => { await click(p, 'Show the two steps'); await p.waitForTimeout(300); },
  descent: async (p) => {
    await setSlider(p, 'Learning rate', 0.3);
    await setSelect(p, 'Speed', 30);
    await click(p, 'Reset'); await click(p, 'Run'); await p.waitForTimeout(2500);
  },
  arm: async (p) => { await click(p, 'Trace a circle'); await p.waitForTimeout(6500); },
  pid: async (p) => { await click(p, 'Classic PID (30, 40, 6)'); await setSelect(p, 'Load step', 'on'); await p.waitForTimeout(300); },
  bayes: async (p) => { for (let i = 0; i < 7; i++) await click(p, 'Step'); await p.waitForTimeout(200); },
  kalman: async (p) => { await p.waitForTimeout(5000); await click(p, 'Pause'); },
  particles: async (p) => { await click(p, 'Start'); await p.waitForTimeout(2500); await click(p, 'Pause'); },
  mapping: async (p) => { await click(p, 'Start'); await p.waitForTimeout(9000); await click(p, 'Pause'); },
  planner: async (p) => { await click(p, 'Race all'); await p.waitForTimeout(2800); },
  fit: async (p) => { await setSelect(p, 'Hold out every third point', 'yes'); await setSlider(p, 'Polynomial degree', 6); await click(p, 'Train'); await p.waitForTimeout(3000); await click(p, 'Pause'); },
  conv: async (p) => { const b = await p.$('.labcv'); const r = await b.boundingBox(); await p.mouse.move(r.x + r.width * 0.72, r.y + r.height * 0.42); await p.waitForTimeout(200); },
  agent: async (p) => { await p.selectOption('.labctl select >> nth=0', '5'); await p.selectOption('.labctl select >> nth=1', 'gullible'); await click(p, 'Run to end'); await p.waitForTimeout(150); },
  rover: async (p) => { await setSelect(p, 'Speed', '12'); await click(p, 'Two deliveries'); await p.waitForTimeout(500); for (let i = 0; i < 20; i++) { await click(p, 'Person steps in'); if (await p.evaluate(() => /steps in front/.test(document.querySelector('.agtlog').lastElementChild.textContent))) break; await p.waitForTimeout(300); } await p.waitForTimeout(350); await click(p, 'Pause'); await p.waitForTimeout(150); },
  qlearn: async (p) => { await setSelect(p, 'Run speed', 'turbo'); await click(p, 'Run'); await p.waitForTimeout(1200); await click(p, 'Pause'); await setSelect(p, 'Run speed', 'slow'); await click(p, 'Run'); await p.waitForTimeout(700); await click(p, 'Pause'); await p.waitForTimeout(150); },
  search: async (p) => { await click(p, 'Typos'); await p.waitForTimeout(150); },
  tokens: async (p) => { await click(p, 'Merge ×10'); await click(p, 'Merge ×10'); await click(p, 'Sample 20 words'); await p.waitForTimeout(200); },
  nn: async (p) => { await click(p, 'Train'); await p.waitForTimeout(4000); await click(p, 'Pause'); },
  diffdrive: async (p) => {
    await setSlider(p, 'Right wheel really bigger by', 0.01);
    await setSelect(p, 'Simulation speed', 10);
    await click(p, 'Reset'); await p.waitForTimeout(5500); await click(p, 'Pause');
  },
};

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const html = fs.readFileSync(IN, 'utf8');
  const only = process.env.ONLY ? process.env.ONLY.split(',') : null;   // ONLY=arm,pid for a quick look
  const ready = JSON.parse(html.match(/<script type="application\/json" id="data">([\s\S]*?)<\/script>/)[1]).labsReady.filter(id => !only || only.includes(id));
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 760, height: 1000 }, deviceScaleFactor: 1.5, colorScheme: 'light' });
  await ctx.route(/^https?:/, r => r.abort());
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  for (const id of ready) {
    await page.goto('about:blank');
    await page.goto('file://' + IN + '#lab-' + id);
    await page.waitForSelector('.lab .labcv, .lab .srch', { timeout: 5000 });
    await page.waitForTimeout(600);
    if (SETUP[id]) await SETUP[id](page);
    else await page.waitForTimeout(2500);
    await page.addStyleTag({ content: '.labctl{display:none!important}' });
    await page.waitForTimeout(100);
    const el = await page.$('.lab .labbody');
    await el.screenshot({ path: path.join(OUT, id + '.png') });
    console.log('shot', id);
  }
  await browser.close();
  if (errors.length) { console.error('page errors:\n' + errors.join('\n')); process.exit(1); }
})();
