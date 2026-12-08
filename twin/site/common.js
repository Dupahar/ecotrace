/* Shared helpers for EcoTrace pages (no framework). Exposes window.ET. */
(function () {
  'use strict';
  const TYPES = ['Mobile phones', 'Laptops / Computers', 'Tablets', 'Televisions', 'Refrigerators / Washing machines',
    'Chargers / Earphones / Cables', 'Batteries / Power banks', 'Other electronic appliances'];
  const ICONS = { 'Mobile phones': '📱', 'Laptops / Computers': '💻', 'Tablets': '📲', 'Televisions': '📺',
    'Refrigerators / Washing machines': '🧊', 'Chargers / Earphones / Cables': '🔌', 'Batteries / Power banks': '🔋',
    'Other electronic appliances': '🎛️' };
  const STATUS_LABEL = { pending: 'Booked', assigned: 'Van on the way', collected: 'Collected', handed_over: 'With recycler', cancelled: 'Cancelled' };
  const WIPE_METHODS = { 'factory-reset': 'Factory reset with encryption-key erase', 'software-overwrite': 'Software overwrite of storage',
    'physical-destruction': 'Storage physically destroyed' };
  const SLOT_LABEL = { any: 'Any time', morning: 'Morning 9–12', afternoon: 'Afternoon 12–3', evening: 'Evening 3–6' };
  const STYLE = 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json';

  const $ = id => document.getElementById(id);
  function el(tag, attrs, parent, text) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === 'on') for (const [ev, fn] of Object.entries(v)) e.addEventListener(ev, fn);
      else if (k === 'class') e.className = v;
      else e.setAttribute(k, v === true ? '' : v);
    }
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  const clear = n => { while (n.firstChild) n.removeChild(n.firstChild); return n; };

  async function api(method, path, body, opts) {
    const r = await fetch(path, { method, credentials: 'same-origin',
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : {}, body: body !== undefined ? JSON.stringify(body) : undefined });
    if (r.status === 401 && opts && opts.staff) { location.href = '/login?next=' + encodeURIComponent(location.pathname + location.search); throw new Error('Please sign in'); }
    const ct = r.headers.get('Content-Type') || '';
    const j = ct.includes('json') ? await r.json() : null;
    if (!r.ok) throw new Error((j && j.error) || ('HTTP ' + r.status));
    return j;
  }
  const total = devices => Object.values(devices || {}).reduce((a, v) => a + v, 0);
  const fmtNum = n => (n == null ? '–' : Number(n).toLocaleString('en-IN'));
  const fmtTime = t => t ? new Date(t * 1000).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '–';
  const fmtDate = t => t ? new Date(t * 1000).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '–';
  const ago = t => { if (!t) return '–'; const s = Date.now() / 1000 - t; if (s < 90) return 'just now'; if (s < 5400) return Math.round(s / 60) + ' min ago';
    if (s < 129600) return Math.round(s / 3600) + ' h ago'; return Math.round(s / 86400) + ' d ago'; };
  function toast(msg, ms) {
    const t = el('div', { class: 'toast', role: 'status' }, document.body, msg);
    setTimeout(() => t.remove(), ms || 2600);
  }
  function deviceSummary(devices) {
    return Object.entries(devices || {}).map(([k, n]) => `${ICONS[k] || ''} ${n} × ${k}`).join(' · ');
  }
  function centre() {   // service-area centre from the survey anchors (weighted)
    return fetch('/twin/data/anchors.json').then(r => r.ok ? r.json() : null).then(j => {
      if (!j || !j.anchors || !j.anchors.length) return null;
      const W = j.anchors.reduce((a, x) => a + x.weight, 0);
      return { lon: j.anchors.reduce((a, x) => a + x.lon * x.weight, 0) / W, lat: j.anchors.reduce((a, x) => a + x.lat * x.weight, 0) / W, anchors: j.anchors };
    }).catch(() => null);
  }
  function stream(url, handlers) {   // EventSource with visible connection state and auto-reconnect (browser default + our backoff)
    let es, tries = 0;
    const open = () => {
      es = new EventSource(url);
      for (const [k, fn] of Object.entries(handlers)) if (!k.startsWith('on')) es.addEventListener(k, ev => fn(JSON.parse(ev.data || '{}')));
      es.onopen = () => { tries = 0; handlers.onstate && handlers.onstate(true); };
      es.onerror = () => { handlers.onstate && handlers.onstate(false); if (es.readyState === 2) { setTimeout(open, Math.min(30000, 1000 * 2 ** tries++)); } };
    };
    open();
    return { close: () => es && es.close() };
  }
  window.ET = { TYPES, ICONS, STATUS_LABEL, WIPE_METHODS, SLOT_LABEL, STYLE, $, el, clear, api, total, fmtNum, fmtTime, fmtDate, ago, toast,
    deviceSummary, centre, stream };
})();
