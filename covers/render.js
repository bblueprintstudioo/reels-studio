// Vykreslí covery do PNG 1080×1920.  Použití: node covers/render.js covers.json výstupní/složka
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [spec, out] = process.argv.slice(2);
  const list = JSON.parse(fs.readFileSync(spec, 'utf8'));
  const base = path.dirname(path.resolve(spec));
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  for (const c of list) {
    if (c.photo && !/^(https?|file):/.test(c.photo)) c.photo = 'file://' + path.resolve(base, c.photo);
    await p.addInitScript(`window.COVER = ${JSON.stringify(c)}`);
    await p.goto('file://' + path.join(__dirname, 'cover.html'), { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(300);
    const file = path.join(out, (c.name || 'cover') + '.png');
    await p.screenshot({ path: file });
    console.log(file);
  }
  await b.close();
})();
