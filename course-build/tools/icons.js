// Renders the app icons from icons/*.svg into out/site/icons/*.png with headless Chromium.
// Usage: node tools/icons.js <outdir>   (build.py runs this when the PNGs are missing or older than the SVGs)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const SRC = path.join(__dirname, '..', 'icons');
const out = process.argv[2] || path.join(SRC, 'png');
const jobs = [
  ['icon.svg', 'icon-192.png', 192], ['icon.svg', 'icon-512.png', 512], ['icon.svg', 'favicon-32.png', 32],
  ['maskable.svg', 'maskable-512.png', 512], ['maskable.svg', 'apple-touch-icon.png', 180], ['mono.svg', 'mono-512.png', 512]
];
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ deviceScaleFactor: 1 });
  for (const [svg, png, size] of jobs) {
    const s = fs.readFileSync(path.join(SRC, svg), 'utf8');
    await p.setViewportSize({ width: size, height: size });
    await p.setContent(`<html><body style="margin:0;background:transparent">${s.replace('<svg ', `<svg width="${size}" height="${size}" `)}</body></html>`);
    await p.screenshot({ path: path.join(out, png), omitBackground: true, clip: { x: 0, y: 0, width: size, height: size } });
  }
  await b.close();
  console.log('icons written to', out);
})();
