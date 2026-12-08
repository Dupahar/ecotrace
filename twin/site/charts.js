/* Minimal SVG charts for the ops console, following the dataviz rules: thin marks, 4px rounded data ends anchored
   to the baseline, 2px gaps, recessive grid, one axis, legend for >= 2 series, hover tooltip on every mark, and a
   table view toggle so nothing is colour-only. Series colours: validated pair #257de0 / #f47230 (light surface). */
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const S = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v); if (parent) parent.appendChild(e); return e; };
  const INK = '#1E1B3A', GRID = '#ECE9E1', MUTED = '#6B6880';
  let tip;
  function showTip(ev, html) {
    if (!tip) { tip = document.createElement('div'); tip.className = 'chart tip'; tip.style.position = 'fixed'; document.body.appendChild(tip); }
    tip.innerHTML = html; tip.hidden = false;
    const x = Math.min(window.innerWidth - tip.offsetWidth - 8, ev.clientX + 12), y = Math.max(8, ev.clientY - tip.offsetHeight - 10);
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  }
  const hideTip = () => { if (tip) tip.hidden = true; };
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const niceMax = v => { if (v <= 4) return 4; const p = Math.pow(10, Math.floor(Math.log10(v))); for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= v) return m * p; return v; };
  // rounded top corners only (data end), square at the baseline
  const barPath = (x, y, w, h, r) => { r = Math.min(r, w / 2, h); return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`; };
  const hbarPath = (x, y, w, h, r) => { r = Math.min(r, h / 2, w); return `M${x},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h - r}Q${x + w},${y + h} ${x + w - r},${y + h}H${x}Z`; };

  function withTable(host, title, headers, rows) {
    const bar = document.createElement('div'); bar.className = 'row between'; bar.style.marginBottom = '4px';
    const h = document.createElement('h3'); h.textContent = title; h.style.margin = '0'; bar.appendChild(h);
    const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'btn ghost small'; btn.textContent = 'Table'; bar.appendChild(btn);
    host.appendChild(bar);
    const plot = document.createElement('div'); plot.className = 'chart'; host.appendChild(plot);
    const tb = document.createElement('table'); tb.className = 'data'; tb.hidden = true;
    const thead = tb.createTHead().insertRow(); headers.forEach((x, i) => { const th = document.createElement('th'); th.textContent = x; if (i) th.className = 'num'; thead.appendChild(th); });
    const body = tb.createTBody(); rows.forEach(r => { const tr = body.insertRow(); r.forEach((v, i) => { const td = tr.insertCell(); td.textContent = v; if (i) td.className = 'num'; }); });
    host.appendChild(tb);
    btn.onclick = () => { tb.hidden = !tb.hidden; plot.hidden = !tb.hidden; btn.textContent = tb.hidden ? 'Table' : 'Chart'; };
    return plot;
  }

  /** Daily columns for one or two series. data: [{date, a, b}], series: [{key, label, color}] */
  function columns(host, title, data, series) {
    const plot = withTable(host, title, ['Date', ...series.map(s => s.label)], data.map(d => [d.date, ...series.map(s => d[s.key])]));
    if (series.length > 1) {
      const lg = document.createElement('div'); lg.className = 'legend';
      series.forEach(s => { const sp = document.createElement('span'); const i = document.createElement('i'); i.style.background = s.color; sp.appendChild(i); sp.appendChild(document.createTextNode(s.label)); lg.appendChild(sp); });
      plot.appendChild(lg);
    }
    const W = 640, H = 220, L = 30, R = 8, T = 10, B = 26;
    const max = niceMax(Math.max(1, ...data.flatMap(d => series.map(s => d[s.key]))));
    const svg = S('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': title }, plot);
    const y = v => T + (H - T - B) * (1 - v / max);
    for (let i = 0; i <= 4; i++) {
      const v = max * i / 4, yy = y(v);
      S('line', { x1: L, x2: W - R, y1: yy, y2: yy, stroke: i ? GRID : INK, 'stroke-width': i ? 1 : 1.5 }, svg);
      const t = S('text', { x: L - 6, y: yy + 4, 'text-anchor': 'end', 'font-size': 11, fill: MUTED }, svg); t.textContent = Number.isInteger(v) ? v : v.toFixed(1);
    }
    const slot = (W - L - R) / data.length, gap = 2, bw = Math.max(2, (slot - 6 - gap * (series.length - 1)) / series.length);
    data.forEach((d, i) => {
      const x0 = L + i * slot + 3;
      series.forEach((s, j) => {
        const v = d[s.key]; if (!v) return;
        S('path', { d: barPath(x0 + j * (bw + gap), y(v), bw, y(0) - y(v), 4), fill: s.color }, svg);
      });
      if (i % 5 === 4 || i === data.length - 1) {
        const t = S('text', { x: x0 + slot / 2 - 3, y: H - 8, 'text-anchor': 'middle', 'font-size': 11, fill: MUTED }, svg);
        t.textContent = new Date(d.date + 'T00:00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
      }
      const hit = S('rect', { x: L + i * slot, y: T, width: slot, height: H - T - B, fill: 'transparent' }, svg);
      hit.addEventListener('mousemove', ev => showTip(ev, `<b>${esc(d.date)}</b><br>` + series.map(s => `<span style="color:${s.color}">■</span> ${esc(s.label)}: <b>${d[s.key]}</b>`).join('<br>')));
      hit.addEventListener('mouseleave', hideTip);
    });
  }

  /** Horizontal bars, one series. rows: [{label, value, note?}] */
  function hbars(host, title, rows, color, unit) {
    const plot = withTable(host, title, ['', unit || 'Value'], rows.map(r => [r.label, r.value]));
    if (!rows.length) { const p = document.createElement('p'); p.className = 'empty'; p.textContent = 'No data yet.'; plot.appendChild(p); return; }
    const W = 640, rowH = 30, L = 220, R = 50, H = rows.length * rowH + 6;
    const max = niceMax(Math.max(1, ...rows.map(r => r.value)));
    const svg = S('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': title }, plot);
    S('line', { x1: L, x2: L, y1: 0, y2: H, stroke: INK, 'stroke-width': 1.5 }, svg);
    rows.forEach((r, i) => {
      const yy = i * rowH + 5, w = (W - L - R) * r.value / max;
      const lab = S('text', { x: L - 8, y: yy + 15, 'text-anchor': 'end', 'font-size': 12.5, fill: INK }, svg); lab.textContent = r.label;
      if (r.value) S('path', { d: hbarPath(L, yy, Math.max(w, 2), rowH - 10, 4), fill: color }, svg);
      const v = S('text', { x: L + w + 6, y: yy + 15, 'font-size': 12.5, 'font-weight': 700, fill: INK }, svg); v.textContent = r.value;
      const hit = S('rect', { x: 0, y: yy - 3, width: W, height: rowH, fill: 'transparent' }, svg);
      hit.addEventListener('mousemove', ev => showTip(ev, `<b>${esc(r.label)}</b><br>${r.value} ${esc(unit || '')}${r.note ? '<br>' + esc(r.note) : ''}`));
      hit.addEventListener('mouseleave', hideTip);
    });
  }
  window.ETCharts = { columns, hbars };
})();
