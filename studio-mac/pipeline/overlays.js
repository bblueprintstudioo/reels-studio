// Krok 6: vykreslí průhledné PNG titulků a štítků sekcí podle plan.json → ov/ + ov/manifest.json.
// Brand: titulky styl A (antracitový blok, bílé Nunito 700), všude jedno písmo (Nunito).
const { chromium } = require('playwright');
const fs = require('fs');
const plan = JSON.parse(fs.readFileSync('plan.json', 'utf8'));
const esc = s => String(s).replace(/[&<>]/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[m]));
const CSS = `
*{box-sizing:border-box;margin:0} html,body{background:transparent;width:1080px}
.wrap{width:1080px;display:flex;flex-direction:column;align-items:center;padding:20px 0}
.cap{display:flex;flex-direction:column;align-items:center;font-family:Nunito;font-weight:700;font-size:64px;line-height:1.28;text-align:center;max-width:900px}
.cap .ln{background:rgba(34,35,35,.92);color:#fff;padding:.2em .5em}
.cap em{font-style:normal}
.place{padding:20px 30px;display:flex;flex-direction:column;gap:20px;color:#222323}
.place.light{color:#fff}
.place span{font-family:Nunito;font-weight:700;font-size:30px;letter-spacing:.34em;text-transform:uppercase;text-shadow:0 0 14px rgba(255,255,255,.8)}
.place.light span{text-shadow:0 1px 10px rgba(0,0,0,.45)}
.place i{display:block;width:170px;border-top:2px solid #968e87}
`;
(async () => {
  fs.mkdirSync('ov', { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.setContent(`<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@600;700;800&display=block"><style>${CSS}</style><div id="root"></div>`);
  await p.evaluate(() => Promise.all([document.fonts.load('700 64px Nunito', 'ěščřžýáíéůúťďň'), document.fonts.load('600 28px Nunito')]));
  await p.waitForTimeout(600);
  const man = { captions: [], labels: [] };
  async function shot(file) {
    await p.evaluate(() => document.fonts.ready);
    const el = await p.$('#root > *'); const bb = await el.boundingBox();
    await el.screenshot({ path: 'ov/' + file, omitBackground: true });
    return { file, w: Math.round(bb.width), h: Math.round(bb.height) };
  }
  for (const [i, c] of plan.captions.entries()) {
    const words = c.words.map(w => w.emph ? `<em>${esc(w.w)}</em>` : esc(w.w));
    await p.evaluate(h => { document.getElementById('root').innerHTML = h; },
      `<div class="wrap"><div class="cap" id="c" style="display:block">${words.join(' ')}</div></div>`);
    // rozdělit na vizuální řádky a každý zabalit do vlastního bloku
    await p.evaluate(() => {
      const c = document.getElementById('c'); const parts = c.innerHTML.split(' ');
      c.innerHTML = parts.map(w => `<span class="w">${w}</span>`).join(' ');
      const ws = [...c.querySelectorAll('.w')]; const lines = []; let top = null;
      ws.forEach(w => { const t = Math.round(w.getBoundingClientRect().top); if (top === null || Math.abs(t - top) > 20) { lines.push([]); top = t; } lines[lines.length - 1].push(w.innerHTML); });
      c.innerHTML = lines.map(l => `<span class="ln">${l.join(' ')}</span>`).join(''); c.style.display = '';
    });
    man.captions.push({ ...(await shot(`cap${String(i).padStart(3, '0')}.png`)), s: c.s, e: c.e });
  }
  const tone = plan.labelTone === 'light' ? ' light' : '';
  for (const [i, [t, txt]] of plan.labels.entries()) {
    await p.evaluate(h => { document.getElementById('root').innerHTML = h; }, `<div class="place${tone}"><span>${esc(txt)}</span><i></i></div>`);
    man.labels.push({ ...(await shot(`label${i}.png`)), s: t });
  }
  fs.writeFileSync('ov/manifest.json', JSON.stringify(man, null, 1));
  await b.close();
  console.log(man.captions.length, 'titulků,', man.labels.length, 'štítků');
})();
