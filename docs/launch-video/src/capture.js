// Capture real product screenshots while driving the real UI (headless Edge via CDP).
// Usage: node capture.js <steps.json> <outDir>
// Steps: {vp:{w,h,dpr}} {nav:url} {wait:ms} {until:"js", timeout} {eval:"js"} {click:"css"} {clickAt:"js->{x,y}"}
//        {type:"text"} {key:"Enter"} {shot:"name", rects:{label:"css"}}
// Every click and requested rect is written to <outDir>/meta.json (CSS px in the viewport) so the video's cursor
// lands exactly where the real click happened.
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');

const steps = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const outDir = process.argv[3];
fs.mkdirSync(outDir, { recursive: true });
const metaPath = path.join(outDir, 'meta.json');
const meta = fs.existsSync(metaPath) ? JSON.parse(fs.readFileSync(metaPath, 'utf8')) : {};
const browser = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const port = 9341;
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'etv-cdp-'));
const proc = spawn(browser, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--use-angle=swiftshader',
  '--enable-unsafe-swiftshader', '--hide-scrollbars', '--window-size=1600,900', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  let target;
  for (let i = 0; i < 60 && !target; i++) {
    try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page'); } catch (e) { await sleep(200); }
  }
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener('open', r));
  let id = 0; const pending = new Map();
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    if (m.method === 'Runtime.exceptionThrown') console.log('[exception]', (m.params.exceptionDetails.exception || {}).description || m.params.exceptionDetails.text);
  });
  const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const ev = async expr => { const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); return r.result && r.result.result ? r.result.result.value : undefined; };
  await send('Runtime.enable'); await send('Page.enable');
  let vp = { w: 1600, h: 900, dpr: 1 };
  let lastClick = null;
  const mouse = async (x, y) => {
    for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 });
  };
  for (const s of steps) {
    if (s.vp) { vp = s.vp; await send('Emulation.setDeviceMetricsOverride', { width: vp.w, height: vp.h, deviceScaleFactor: vp.dpr, mobile: false }); }
    if (s.geo) {   // device GPS for the page (the driver app's real "Start sharing GPS" path reads this)
      await send('Browser.grantPermissions', { permissions: ['geolocation'], origin: s.geo.origin });
      await send('Emulation.setGeolocationOverride', { latitude: s.geo.lat, longitude: s.geo.lon, accuracy: 15 });
    }
    if (s.nav) { await send('Page.navigate', { url: s.nav }); await sleep(s.navWait || 2500); }
    if (s.wait) await sleep(s.wait);
    if (s.until) {
      const t0 = Date.now(); let ok = false;
      while (Date.now() - t0 < (s.timeout || 15000)) { if (await ev(s.until)) { ok = true; break; } await sleep(200); }
      console.log('[until]', ok ? 'ok' : 'TIMEOUT', s.until.slice(0, 80));
    }
    if (s.eval) console.log('[eval]', String(JSON.stringify(await ev(s.eval))).slice(0, 600));
    if (s.click || s.clickAt) {
      const pt = s.click
        ? await ev(`(()=>{const e=document.querySelector(${JSON.stringify(s.click)}); if(!e) return null; e.scrollIntoView({block:'nearest'}); const r=e.getBoundingClientRect(); return {x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height,l:r.x,t:r.y}})()`)
        : await ev(s.clickAt);
      if (!pt) { console.log('[click] NOT FOUND', s.click || s.clickAt); continue; }
      await sleep(150);
      await mouse(pt.x, pt.y);
      lastClick = { x: pt.x, y: pt.y, w: pt.w, h: pt.h, l: pt.l, t: pt.t };
      console.log('[click]', s.click || 'at', JSON.stringify(lastClick));
      if (s.as) meta[s.as] = { ...lastClick, vp };
    }
    if (s.type) { await send('Input.insertText', { text: s.type }); }
    if (s.key) {
      await send('Input.dispatchKeyEvent', { type: 'keyDown', key: s.key, code: s.key, windowsVirtualKeyCode: s.key === 'Enter' ? 13 : 0 });
      await send('Input.dispatchKeyEvent', { type: 'keyUp', key: s.key, code: s.key, windowsVirtualKeyCode: s.key === 'Enter' ? 13 : 0 });
    }
    if (s.shot) {
      const rects = {};
      for (const [k, sel] of Object.entries(s.rects || {})) {
        rects[k] = await ev(`(()=>{const e=document.querySelector(${JSON.stringify(sel)}); if(!e) return null; const r=e.getBoundingClientRect(); return {l:r.x,t:r.y,w:r.width,h:r.height}})()`);
      }
      const r = await send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(outDir, s.shot + '.png'), Buffer.from(r.result.data, 'base64'));
      meta[s.shot] = { vp, rects, lastClick };
      console.log('[shot]', s.shot, JSON.stringify(rects));
    }
  }
  fs.writeFileSync(metaPath, JSON.stringify(meta, null, 1));
  ws.close(); proc.kill();
  setTimeout(() => process.exit(0), 300);
})().catch(e => { console.error(e); proc.kill(); process.exit(1); });
