// Reels Studio – lokální server pro Mac. Spuštění: node server.js  → http://localhost:4790
// Bez závislostí (jen vestavěné moduly Node). Zakázky leží v ./jobs/<id>/.
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');
const { spawn, execFile } = require('child_process');

const APP = __dirname;
const JOBS = path.join(APP, 'jobs');
const PORT = +process.env.PORT || 4790;
const CLAUDE = process.env.CLAUDE_BIN || 'claude';
const PY = fs.existsSync(path.join(APP, '.venv/bin/python3')) ? path.join(APP, '.venv/bin/python3') : 'python3';
fs.mkdirSync(JOBS, { recursive: true });

const running = new Map();   // id -> child process
const queue = [];            // [{id, kind, text}]

const readJSON = (f, d) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return d; } };
const writeJSON = (f, v) => fs.writeFileSync(f, JSON.stringify(v, null, 1));
const jobDir = id => path.join(JOBS, id.replace(/[^a-z0-9-]/gi, ''));

function jobInfo(id) {
  const d = jobDir(id);
  const meta = readJSON(path.join(d, 'meta.json'), null);
  if (!meta) return null;
  const st = readJSON(path.join(d, 'status.json'), {});
  const outs = fs.existsSync(path.join(d, 'out')) ? fs.readdirSync(path.join(d, 'out')) : [];
  const versions = outs.map(f => (f.match(/^v(\d+)\.mp4$/) || [])[1]).filter(Boolean).map(Number).sort((a, b) => a - b);
  let stage = meta.stage;
  if (stage === 'working') {
    if (running.has(id) || queue.some(q => q.id === id)) stage = 'working';
    else if (st.state === 'review') stage = 'review';
    else stage = 'error';
  }
  const notes = fs.existsSync(path.join(d, 'notes.md')) ? fs.readFileSync(path.join(d, 'notes.md'), 'utf8') : '';
  const srcs = fs.existsSync(path.join(d, 'src')) ? fs.readdirSync(path.join(d, 'src')) : [];
  return { ...meta, stage, step: st.step || '', queued: queue.findIndex(q => q.id === id), versions,
    startedAt: st.state === 'processing' ? (st.startedAt || null) : null,
    covers: outs.filter(f => /^cover-v\d+\.png$/.test(f)).sort(), notes, sources: srcs };
}

function prompt(id, kind, text) {
  const d = jobDir(id);
  if (kind === 'feedback') {
    return `Jsi střihač reelsek ve Studiu Lucie Tomanové. Pracuješ ve složce zakázky ${d}.
Přečti ${APP}/CLAUDE.md a ${APP}/PRODUCTION.md (část „Připomínky“) a postupuj podle nich.
Lucie poslala k poslední verzi tyto připomínky (jsou i ve feedback.json):
"""${text}"""`;
  }
  return `Jsi střihač reelsek ve Studiu Lucie Tomanové. Pracuješ ve složce zakázky ${d}.
Přečti ${APP}/CLAUDE.md a ${APP}/PRODUCTION.md a postupuj podle nich krok za krokem.
Zadání od Lucie je v brief.json, video a případná fotka na cover jsou ve složce src/.`;
}

function pump() {
  if (running.size || !queue.length) return;
  const { id, kind, text } = queue.shift();
  const d = jobDir(id);
  const log = fs.openSync(path.join(d, 'claude.log'), 'a');
  fs.writeSync(log, `\n===== ${new Date().toISOString()} ${kind} =====\n`);
  writeJSON(path.join(d, 'status.json'), { ...readJSON(path.join(d, 'status.json'), {}), state: 'processing', step: 'Claude začíná pracovat', startedAt: Date.now() });
  const args = ['-p', prompt(id, kind, text), '--add-dir', APP, '--permission-mode', 'acceptEdits',
    '--allowedTools', 'Bash Read Write Edit Glob Grep'];
  const env = { ...process.env, REELS_APP: APP, REELS_PY: PY, PATH: `${path.join(APP, '.venv/bin')}:${path.join(APP, 'node_modules/.bin')}:/opt/homebrew/bin:/usr/local/bin:${process.env.PATH}` };
  const ch = spawn(CLAUDE, args, { cwd: d, env, stdio: ['ignore', log, log] });
  running.set(id, ch);
  ch.on('error', e => { fs.writeSync(log, `\nNepodařilo se spustit Claude: ${e.message}\n`); });
  ch.on('close', code => {
    running.delete(id);
    fs.writeSync(log, `\n===== konec (${code}) =====\n`); fs.closeSync(log);
    const st = readJSON(path.join(d, 'status.json'), {});
    if (st.state !== 'review') writeJSON(path.join(d, 'status.json'), { ...st, state: 'error', step: st.step ? `Zastaveno u kroku: ${st.step}` : 'Claude skončil dřív, než bylo video hotové' });
    pump();
  });
}

function enqueue(id, kind, text) {
  const d = jobDir(id); const meta = readJSON(path.join(d, 'meta.json'));
  meta.stage = 'working'; writeJSON(path.join(d, 'meta.json'), meta);
  queue.push({ id, kind, text }); pump();
}

function body(req) {
  return new Promise((res, rej) => { let b = ''; req.on('data', c => { b += c; if (b.length > 1e6) req.destroy(); }); req.on('end', () => { try { res(b ? JSON.parse(b) : {}); } catch (e) { rej(e); } }); });
}
function send(res, code, obj) { res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8' }); res.end(JSON.stringify(obj)); }

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp4': 'video/mp4', '.mov': 'video/quicktime', '.json': 'application/json', '.md': 'text/plain; charset=utf-8', '.svg': 'image/svg+xml' };
function serveFile(req, res, file) {
  fs.stat(file, (err, st) => {
    if (err || !st.isFile()) { res.writeHead(404); return res.end(); }
    const type = MIME[path.extname(file).toLowerCase()] || 'application/octet-stream';
    const range = req.headers.range && req.headers.range.match(/bytes=(\d*)-(\d*)/);
    if (range) {
      const start = range[1] ? +range[1] : 0, end = range[2] ? +range[2] : st.size - 1;
      res.writeHead(206, { 'Content-Type': type, 'Content-Range': `bytes ${start}-${end}/${st.size}`, 'Accept-Ranges': 'bytes', 'Content-Length': end - start + 1 });
      fs.createReadStream(file, { start, end }).pipe(res);
    } else {
      res.writeHead(200, { 'Content-Type': type, 'Content-Length': st.size, 'Accept-Ranges': 'bytes', 'Cache-Control': 'no-cache' });
      fs.createReadStream(file).pipe(res);
    }
  });
}

const server = http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://localhost');
  const p = u.pathname.split('/').filter(Boolean);
  // Tento Mac i zařízení na domácí Wi‑Fi (telefon) mají plný přístup – včetně nahrávání.
  // Z veřejné sítě (kdyby se server někam vystavil) jen stahování hotových souborů.
  const ra = (req.socket.remoteAddress || '').replace(/^::ffff:/, '');
  const local = ra === '127.0.0.1' || ra === '::1';
  const lan = /^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.|169\.254\.)/.test(ra);
  const trusted = local || lan;
  if (!trusted && !(req.method === 'GET' && p[0] === 'files')) { res.writeHead(403); return res.end(); }
  try {
    if (req.method === 'GET' && (u.pathname === '/' || u.pathname === '/index.html')) return serveFile(req, res, path.join(APP, 'ui/index.html'));
    if (req.method === 'GET' && p[0] === 'ui') return serveFile(req, res, path.join(APP, 'ui', path.basename(p[1] || '')));
    if (req.method === 'GET' && p[0] === 'files' && p[1]) {
      const d = jobDir(p[1]); const f = path.resolve(d, ...p.slice(2));
      if (!f.startsWith(d + path.sep)) { res.writeHead(403); return res.end(); }
      return serveFile(req, res, f);
    }
    if (p[0] !== 'api') { res.writeHead(404); return res.end(); }
    if (req.method === 'GET' && p[1] === 'lan') {
      const ifs = os.networkInterfaces(); let ip = null, fallback = null;
      for (const nm of Object.keys(ifs)) for (const a of ifs[nm] || []) {
        if (a.family !== 'IPv4' || a.internal) continue;
        if (!fallback) fallback = a.address;
        if (/^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)/.test(a.address)) { ip = a.address; break; }
      }
      return send(res, 200, { ip: ip || fallback, port: PORT });
    }
    if (req.method === 'GET' && p[1] === 'effects') {
      const dir = path.join(APP, 'effects');
      const list = fs.existsSync(dir) ? fs.readdirSync(dir).filter(f => f.endsWith('.json')).map(f => readJSON(path.join(dir, f), null)).filter(Boolean) : [];
      return send(res, 200, list.sort((a, b) => (a.order || 99) - (b.order || 99)).map(({ id, name, desc, input, default: def }) => ({ id, name, desc, input, default: !!def })));
    }

    if (req.method === 'GET' && p[1] === 'jobs' && !p[2]) {
      const ids = fs.readdirSync(JOBS).filter(n => fs.existsSync(path.join(JOBS, n, 'meta.json')));
      return send(res, 200, ids.map(jobInfo).filter(Boolean).sort((a, b) => b.created - a.created));
    }
    if (req.method === 'POST' && p[1] === 'jobs' && !p[2]) {
      const b = await body(req);
      const name = String(b.name || 'Nové reelsko').slice(0, 80);
      const slug = name.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40) || 'reelsko';
      const id = `${new Date().toISOString().slice(0, 10)}-${slug}-${Math.random().toString(36).slice(2, 6)}`;
      const d = jobDir(id); fs.mkdirSync(path.join(d, 'src'), { recursive: true });
      const format = b.format === 'story' ? 'story' : 'reel';
      writeJSON(path.join(d, 'meta.json'), { id, name, created: Date.now(), stage: 'draft', format });
      writeJSON(path.join(d, 'brief.json'), { name, format, type: b.type || 'pracovni', text: String(b.text || ''), coverTitle: String(b.coverTitle || ''), coverSub: String(b.coverSub || ''), coverVariant: ['foto', 'svetly', 'tmavy'].includes(b.coverVariant) ? b.coverVariant : 'foto', effects: format === 'story' ? [] : (Array.isArray(b.effects) ? b.effects.map(String) : ['zoom', 'labels', 'progress']), maxSeconds: +b.maxSeconds || 60 });
      return send(res, 200, { id });
    }
    const id = p[2]; const d = id && jobDir(id);
    if (!d || !fs.existsSync(path.join(d, 'meta.json'))) return send(res, 404, { error: 'Zakázka neexistuje' });

    if (req.method === 'PUT' && p[3] === 'upload') {
      const k = u.searchParams.get('kind'); const kind = ['cover', 'asset'].includes(k) ? k : 'video';
      const ext = (path.extname(u.searchParams.get('name') || '') || (kind === 'video' ? '.mov' : '.jpg')).toLowerCase().replace(/[^.a-z0-9]/g, '');
      let file;
      if (kind === 'asset') {
        const eff = String(u.searchParams.get('effect') || 'obrazky').replace(/[^a-z0-9-]/g, '') || 'obrazky';
        const ad = path.join(d, 'src', 'effects', eff); fs.mkdirSync(ad, { recursive: true });
        file = path.join(ad, `${String(fs.readdirSync(ad).length + 1).padStart(2, '0')}${ext}`);
      } else {
        const n = kind === 'video' ? fs.readdirSync(path.join(d, 'src')).filter(f => f.startsWith('video')).length : 0;
        file = path.join(d, 'src', kind === 'video' ? `video${String(n + 1).padStart(2, '0')}${ext}` : `cover${ext}`);
      }
      const ws = fs.createWriteStream(file);
      req.pipe(ws);
      ws.on('finish', () => send(res, 200, { ok: true, file: path.basename(file) }));
      ws.on('error', e => send(res, 500, { error: e.message }));
      return;
    }
    if (req.method === 'POST' && p[3] === 'start') { enqueue(id, 'start'); return send(res, 200, jobInfo(id)); }
    if (req.method === 'POST' && p[3] === 'feedback') {
      const b = await body(req); const text = String(b.text || '').trim();
      if (!text) return send(res, 400, { error: 'Prázdné připomínky' });
      const fb = readJSON(path.join(d, 'feedback.json'), []); fb.push({ at: Date.now(), afterVersion: jobInfo(id).versions.slice(-1)[0] || 0, text });
      writeJSON(path.join(d, 'feedback.json'), fb);
      enqueue(id, 'feedback', text); return send(res, 200, jobInfo(id));
    }
    if (req.method === 'POST' && p[3] === 'retry') { const fb = readJSON(path.join(d, 'feedback.json'), []); enqueue(id, fb.length ? 'feedback' : 'start', fb.length ? fb[fb.length - 1].text : ''); return send(res, 200, jobInfo(id)); }
    if (req.method === 'POST' && ['approve', 'posted', 'unpost'].includes(p[3])) {
      const meta = readJSON(path.join(d, 'meta.json'));
      meta.stage = p[3] === 'approve' ? 'approved' : p[3] === 'posted' ? 'posted' : 'approved';
      writeJSON(path.join(d, 'meta.json'), meta); return send(res, 200, jobInfo(id));
    }
    if (req.method === 'POST' && p[3] === 'tocheck') {
      const meta = readJSON(path.join(d, 'meta.json')); meta.stage = 'working'; writeJSON(path.join(d, 'meta.json'), meta);
      const sp = path.join(d, 'status.json'); writeJSON(sp, { ...readJSON(sp, {}), state: 'review' });
      return send(res, 200, jobInfo(id));
    }
    if (req.method === 'POST' && p[3] === 'rename') {
      const b = await body(req); const name = String(b.name || '').trim().slice(0, 80);
      if (!name) return send(res, 400, { error: 'Prázdný název' });
      const meta = readJSON(path.join(d, 'meta.json')); meta.name = name; writeJSON(path.join(d, 'meta.json'), meta);
      const brief = readJSON(path.join(d, 'brief.json'), null); if (brief) { brief.name = name; writeJSON(path.join(d, 'brief.json'), brief); }
      return send(res, 200, jobInfo(id));
    }
    if (req.method === 'POST' && p[3] === 'reveal') {
      const info = jobInfo(id); const v = info.versions.slice(-1)[0];
      const f = v ? path.join(d, 'out', `v${v}.mp4`) : d;
      execFile('open', ['-R', f], () => {}); return send(res, 200, { ok: true });
    }
    if (req.method === 'GET' && p[3] === 'log') {
      const f = path.join(d, 'claude.log'); const t = fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : '';
      return send(res, 200, { log: t.slice(-6000) });
    }
    if (req.method === 'POST' && p[3] === 'delete') {
      if (running.has(id)) return send(res, 409, { error: 'Zakázka se právě zpracovává' });
      const i = queue.findIndex(q => q.id === id); if (i >= 0) queue.splice(i, 1);
      fs.rmSync(d, { recursive: true, force: true }); return send(res, 200, { ok: true });
    }
    send(res, 404, { error: 'Neznámá akce' });
  } catch (e) { send(res, 500, { error: e.message }); }
});
server.listen(PORT, '0.0.0.0', () => {
  console.log(`Reels Studio běží na http://localhost:${PORT}`);
  // zakázky, které při minulém vypnutí zůstaly rozpracované, označit k obnovení
  for (const n of fs.readdirSync(JOBS)) {
    const st = readJSON(path.join(JOBS, n, 'status.json'), null);
    if (st && st.state === 'processing') writeJSON(path.join(JOBS, n, 'status.json'), { ...st, state: 'error', step: 'Přerušeno vypnutím Studia' });
  }
});
