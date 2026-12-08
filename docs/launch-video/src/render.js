// Preview renderer for OpenMotion-contract scenes: resolves the injection tokens like OpenMotion does, then seeks
// window.__SCENE_TIMELINE__ frame by frame in headless Edge and captures each frame.
// Usage: node render.js <workdir> stills            -> stills/NN_t.png at 10/50/90% (+ sheet input)
//        node render.js <workdir> frames [fps]      -> frames/%05d.jpg + sfx.json
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');

const W = path.resolve(process.argv[2]), MODE = process.argv[3] || 'stills', FPS = +(process.argv[4] || 30);
const FONTDIR = 'C:/Users/mahaj/AppData/Local/Programs/openmotion/resources/fonts';
const R = path.join(W, 'render');
fs.mkdirSync(path.join(R, 'assets'), { recursive: true });
fs.mkdirSync(path.join(R, 'fonts'), { recursive: true });
for (const f of fs.readdirSync(path.join(W, 'shots'))) if (f.endsWith('.png')) fs.copyFileSync(path.join(W, 'shots', f), path.join(R, 'assets', f));
for (const f of fs.readdirSync(FONTDIR)) fs.copyFileSync(path.join(FONTDIR, f), path.join(R, 'fonts', f));
fs.copyFileSync(path.join(W, 'lib', 'gsap.min.js'), path.join(R, 'gsap.min.js'));
const face = (fam, file, wt) => `@font-face{font-family:'${fam}';src:url(fonts/${file}) format('woff2');font-weight:${wt};font-style:normal}`;
const FONTS = [face('Display', 'archivo-latin-600-normal.woff2', 600), face('Display', 'archivo-latin-900-normal.woff2', 900),
  face('Body', 'archivo-latin-300-normal.woff2', 300), face('Body', 'archivo-latin-400-normal.woff2', 400),
  face('Mono', 'jetbrains-mono-latin-500-normal.woff2', 500)].join('\n');
const scenes = JSON.parse(fs.readFileSync(path.join(W, 'scenes', 'scenes.json'), 'utf8'));
for (const s of scenes) {
  const html = fs.readFileSync(path.join(W, 'scenes', s.file), 'utf8')
    .replaceAll('{{FONTS_CSS}}', FONTS).replaceAll('{{W}}', '1920').replaceAll('{{H}}', '1080')
    .replaceAll('{{GSAP}}', '<script src="gsap.min.js"></script>').replace(/\{\{ASSET:([^}]+)\}\}/g, '$1');
  fs.writeFileSync(path.join(R, s.file), html);
}

const port = 9353;
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'etv-render-'));
const proc = spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', ['--headless=new', `--remote-debugging-port=${port}`,
  `--user-data-dir=${profile}`, '--hide-scrollbars', '--allow-file-access-from-files', '--force-color-profile=srgb', '--disable-gpu', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--disable-features=CalculateNativeWinOcclusion', '--window-size=1920,1080', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  let target;
  for (let i = 0; i < 60 && !target; i++) {
    try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page'); } catch (e) { await sleep(200); }
  }
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener('open', r));
  let id = 0; const pending = new Map(); const errors = [];
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    if (m.method === 'Runtime.exceptionThrown') errors.push((m.params.exceptionDetails.exception || {}).description || m.params.exceptionDetails.text);
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push(m.params.args.map(a => a.value || a.description).join(' '));
  });
  const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const withTimeout = (pr, ms) => Promise.race([pr, new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), ms))]);
  const ev = async e => { const r = await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }); return r.result && r.result.result ? r.result.result.value : undefined; };
  await send('Runtime.enable'); await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  const out = path.join(W, MODE === 'stills' ? 'stills' : 'frames');
  fs.mkdirSync(out, { recursive: true });
  let frameNo = 0, offset = 0; const sfx = [];
  for (const s of scenes) {
    errors.length = 0;
    await send('Page.navigate', { url: 'file:///' + path.join(R, s.file).replace(/\\/g, '/') });
    await sleep(600);
    const info = await ev(`(async()=>{await document.fonts.ready; await Promise.all([...document.images].map(i=>i.complete?1:new Promise(r=>{i.onload=i.onerror=r})));
      const tl=window.__SCENE_TIMELINE__; return {ok:!!tl, dur:window.__SCENE_DURATION__, tlDur: tl && tl.duration(), imgs:[...document.images].filter(i=>!i.naturalWidth).map(i=>i.src), sfx: window.__SFX||[]}})()`);
    if (!info || !info.ok) { console.log('NO TIMELINE', s.file, errors); continue; }
    if (info.imgs.length) console.log('BROKEN IMAGES', s.file, info.imgs);
    if (errors.length) console.log('ERRORS', s.file, errors);
    for (const [k, t] of info.sfx) sfx.push([k, +(offset + t).toFixed(3)]);
    const times = MODE === 'stills' ? [0.1, 0.5, 0.9].map(p => +(p * s.durationSec).toFixed(2)) : null;
    const n = MODE === 'stills' ? times.length : Math.round(s.durationSec * FPS);
    for (let f = 0; f < n; f++) {
      const t = MODE === 'stills' ? times[f] : f / FPS;
      const name = MODE === 'stills' ? `${s.file.slice(0, 2)}_${String(t).padStart(5, '0')}.png` : `${String(frameNo++).padStart(5, '0')}.jpg`;
      if (MODE !== 'stills' && fs.existsSync(path.join(out, name))) continue;   // resume
      for (let attempt = 0; ; attempt++) {
        try {
          await withTimeout(ev(`window.__SCENE_TIMELINE__.pause(); window.__SCENE_TIMELINE__.seek(${t}, false); 1`), 10000);
          const r = await withTimeout(send('Page.captureScreenshot', MODE === 'stills' ? { format: 'png' } : { format: 'jpeg', quality: 93, optimizeForSpeed: true }), 15000);
          fs.writeFileSync(path.join(out, name), Buffer.from(r.result.data, 'base64'));
          break;
        } catch (e) {
          console.log('hang at', name, '- restarting browser'); proc.kill(); process.exit(3);
          console.log('retry', name, e.message);
          pending.clear();
          await send('Page.navigate', { url: 'file:///' + path.join(R, s.file).split(path.sep).join('/') });
          await sleep(1500);
          await ev(`document.fonts.ready.then(()=>1)`);
        }
      }
    }
    offset += s.durationSec;
    console.log('done', s.file, s.name, `${s.durationSec}s (timeline ${info.tlDur && info.tlDur.toFixed(2)})`);
  }
  if (MODE !== 'stills') fs.writeFileSync(path.join(W, 'sfx.json'), JSON.stringify({ total: offset, events: sfx, scenes: scenes.map(s => [s.name, s.durationSec]) }));
  ws.close(); proc.kill();
  setTimeout(() => process.exit(0), 300);
})().catch(e => { console.error(e); proc.kill(); process.exit(1); });
