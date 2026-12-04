const { chromium } = require('playwright');
const fs = require('fs');
const plan = JSON.parse(fs.readFileSync('plan.json','utf8'));
const esc = s => s.replace(/[&<>]/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[m]));
const CSS = `
*{box-sizing:border-box;margin:0} html,body{background:transparent;width:1080px}
.wrap{width:1080px;display:flex;flex-direction:column;align-items:center;padding:20px 0}
.cap{display:flex;flex-direction:column;align-items:center;font-family:Nunito;font-weight:700;font-size:64px;line-height:1.28;text-align:center;max-width:900px}
.cap .ln{background:rgba(34,35,35,.92);color:#fff;padding:.2em .5em}
.cap em{font-style:normal}
.hook{width:960px;color:#222323;padding:40px 30px;text-align:center;display:flex;flex-direction:column;align-items:center}
.hook .k{font-family:Nunito;font-weight:700;font-size:30px;letter-spacing:.32em;text-transform:uppercase;padding-left:.32em;color:#222323;text-shadow:0 0 18px #fff,0 0 8px #fff}
.hook h4{font-family:Nunito;font-weight:800;font-size:92px;line-height:1.12;margin-top:20px;text-wrap:balance;text-shadow:0 0 30px rgba(255,255,255,.95),0 0 12px rgba(255,255,255,.9)}
.hook h4 em{font-style:normal}
.hook i{display:block;border-top:3px solid #968e87;margin-top:30px;width:170px}
.place{padding:20px 30px;display:flex;flex-direction:column;gap:20px;color:#222323}
.place span{font-family:Nunito;font-weight:700;font-size:30px;letter-spacing:.34em;text-transform:uppercase}
.place i{display:block;width:170px;border-top:2px solid #968e87}
.card{width:842px;background:#f0f1f0;color:#222323;padding:86px 76px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:42px}
.card .k{font-family:Nunito;font-weight:600;font-size:27px;letter-spacing:.32em;text-transform:uppercase;color:#5f5a56}
.card h4{font-family:Nunito;font-weight:800;font-size:70px;line-height:1.15;text-wrap:balance}
.card h4 em{font-style:normal;color:#968e87}
.card .btn{background:#968e87;color:#fff;font-family:Nunito;font-size:29px;font-weight:600;letter-spacing:.3em;text-transform:uppercase;padding:28px 54px}
.card small{font-family:Nunito;font-size:32px;letter-spacing:.06em}
`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.setContent(`<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Forum&family=Nunito:wght@600;700;800&display=block"><style>${CSS}</style><div id="root"></div>`);
  await p.evaluate(() => document.fonts.load('700 64px Nunito', 'ěščřžýáíéůú')); await p.evaluate(() => document.fonts.load('400 64px Forum', 'ěščřžýáíéůú'));
  await p.evaluate(() => document.fonts.load('600 28px Nunito')); await p.waitForTimeout(800);
  const man = {captions:[], labels:[]};
  async function shot(html, file){
    await p.evaluate(h => { document.getElementById('root').innerHTML = h; }, html);
    await p.evaluate(() => document.fonts.ready);
    const el = await p.$('#root > *'); const bb = await el.boundingBox();
    await el.screenshot({ path: 'ov/'+file, omitBackground: true });
    return { file, w: Math.round(bb.width), h: Math.round(bb.height) };
  }
  for (const [i,c] of plan.captions.entries()) {
    // build lines: let browser wrap within 900px by measuring words
    const words = c.words.map(w => w.emph ? `<em>${esc(w.w)}</em>` : esc(w.w));
    const html = `<div class="wrap"><div class="cap" id="c" style="display:block">${words.join(' ')}</div></div>`;
    await p.evaluate(h => { document.getElementById('root').innerHTML = h; }, html);
    // split into visual lines -> wrap each in .ln
    await p.evaluate(() => {
      const c = document.getElementById('c'); const html = c.innerHTML.split(' ');
      c.innerHTML = html.map(w => `<span class="w">${w}</span>`).join(' ');
      const ws=[...c.querySelectorAll('.w')]; const lines=[]; let top=null;
      ws.forEach(w => { const t=Math.round(w.getBoundingClientRect().top); if(top===null||Math.abs(t-top)>20){lines.push([]);top=t;} lines[lines.length-1].push(w.innerHTML); });
      c.innerHTML = lines.map(l => `<span class="ln">${l.join(' ')}</span>`).join(''); c.style.display='';
    });
    const r = await shot(null === 1 ? '' : await p.evaluate(() => document.getElementById('root').innerHTML), `cap${String(i).padStart(3,'0')}.png`);
    man.captions.push({ ...r, s: c.s, e: c.e });
  }
  man.hook = await shot(`<div class="hook"><p class="k">Webdesign × AI</p><h4>Opravuji web po <em>AI</em></h4><i></i></div>`, 'hook.png');
  for (const [i,[t,txt]] of plan.labels.entries()) man.labels.push({ ...(await shot(`<div class="place"><span>${esc(txt)}</span><i></i></div>`, `label${i}.png`)), s: t });
  man.card = await shot(`<div class="card"><span class="k">Uložte si to</span><h4>AI ano, ale ne <em>slepě</em></h4><span class="btn">lucietomanova.cz</span><small>@lucie.tomanova</small></div>`, 'card.png');
  fs.writeFileSync('ov/manifest.json', JSON.stringify(man, null, 1));
  await b.close(); console.log(man.captions.length, 'captions');
})();
