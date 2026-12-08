// End-to-end browser check via the Chrome DevTools Protocol (Edge/Chrome, headless).
// Usage: node tests/browser_check.js <url> <outDir> [steps-json]
// Requires the page to be served over http (python -m http.server from the project root).
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

const url = process.argv[2] || 'http://127.0.0.1:8765/twin/index.html';
const outDir = process.argv[3] || '.';
const steps = JSON.parse(process.argv[4] || '[]');   // [{wait: ms} | {eval: "js"} | {shot: "name"}]
const browser = process.env.BROWSER || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const port = 9333;
const profile = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'twin-cdp-'));

const proc = spawn(browser, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--window-size=1600,950', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  let target;
  for (let i = 0; i < 50 && !target; i++) {
    try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page'); } catch (e) { await sleep(200); }
  }
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener('open', r));
  let id = 0; const pending = new Map();
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) console.log('[console.' + m.params.type + ']', m.params.args.map(a => a.value || a.description).join(' ').slice(0, 300));
    if (m.method === 'Runtime.exceptionThrown') console.log('[exception]', (m.params.exceptionDetails.exception || {}).description || m.params.exceptionDetails.text);
  });
  const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await send('Runtime.enable'); await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 950, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  for (const s of steps) {
    if (s.wait) await sleep(s.wait);
    if (s.eval) {
      const r = await send('Runtime.evaluate', { expression: s.eval, awaitPromise: true, returnByValue: true });
      const res = r.result || {};
      if (res.exceptionDetails) console.log('[eval error]', (res.exceptionDetails.exception || {}).description || res.exceptionDetails.text);
      else console.log('[eval]', String(JSON.stringify(res.result ? res.result.value : res)).slice(0, 1500));
    }
    if (s.clickAt) {   // JS expression returning {x, y} in page pixels; dispatches a real mouse click there
      const r = await send('Runtime.evaluate', { expression: s.clickAt, returnByValue: true });
      const pt = r.result.result && r.result.result.value;
      if (pt) {
        for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) {
          await send('Input.dispatchMouseEvent', { type, x: pt.x, y: pt.y, button: 'left', clickCount: 1 });
        }
        console.log('[click]', JSON.stringify(pt));
      }
    }
    if (s.shot) {
      const r = await send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(outDir, s.shot + '.png'), Buffer.from(r.result.data, 'base64'));
      console.log('[shot]', s.shot);
    }
  }
  ws.close(); proc.kill();
  process.exit(0);
})().catch(e => { console.error(e); proc.kill(); process.exit(1); });
