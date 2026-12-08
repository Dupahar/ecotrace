/* EcoTrace — small SVG chart helpers (no external libraries). All labels are set via textContent. */
(function (root) {
  'use strict';
  const SVGNS = 'http://www.w3.org/2000/svg';

  function svgEl(tag, attrs, parent) {
    const e = document.createElementNS(SVGNS, tag);
    for (const k in attrs || {}) {
      if (k === 'style') Object.assign(e.style, attrs.style);
      else if (k === 'text') e.textContent = attrs.text;
      else e.setAttribute(k, attrs[k]);
    }
    if (parent) parent.appendChild(e);
    return e;
  }
  function el(tag, attrs, parent) {
    const e = document.createElement(tag);
    for (const k in attrs || {}) {
      if (k === 'text') e.textContent = attrs.text;
      else if (k === 'class') e.className = attrs[k];
      else if (k === 'style') Object.assign(e.style, attrs.style);
      else e.setAttribute(k, attrs[k]);
    }
    if (parent) parent.appendChild(e);
    return e;
  }
  const clear = node => { while (node.firstChild) node.removeChild(node.firstChild); };

  // Rounded data-end, square at baseline (horizontal bar growing right)
  function hBarPath(x, y, w, h, r) {
    r = Math.min(r, w, h / 2);
    if (w <= 0) return '';
    return `M${x},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${y + h - r} Q${x + w},${y + h} ${x + w - r},${y + h} H${x} Z`;
  }

  // ---------------------------------------------------------------- tooltip
  let tip;
  function tooltip(evt, rows, title) {
    if (!tip) tip = el('div', { class: 'tooltip', role: 'status' }, document.body);
    clear(tip);
    if (title) el('div', { class: 'tt-title', text: title }, tip);
    for (const r of rows) {
      const row = el('div', { class: 'tt-row' }, tip);
      if (r.color) el('span', { class: 'tt-key', style: { background: r.color } }, row);
      el('strong', { text: r.value }, row);
      if (r.label) el('span', { class: 'tt-label', text: r.label }, row);
    }
    tip.style.display = 'block';
    const pad = 14, bw = tip.offsetWidth, bh = tip.offsetHeight;
    let x = evt.clientX + pad, y = evt.clientY + pad;
    if (x + bw > window.innerWidth - 8) x = evt.clientX - bw - pad;
    if (y + bh > window.innerHeight - 8) y = evt.clientY - bh - pad;
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  }
  function hideTip() { if (tip) tip.style.display = 'none'; }
  function focusTip(target, rows, title) {
    const b = target.getBoundingClientRect();
    tooltip({ clientX: b.right, clientY: b.top }, rows, title);
  }

  // ---------------------------------------------------------------- horizontal bars with optional 95% CI whiskers
  function hbar(container, rows, opts) {
    opts = Object.assign({ max: 1, format: v => Math.round(v * 100) + '%', ci: true, color: 'var(--series-1)' }, opts);
    clear(container);
    const W = Math.max(280, container.clientWidth || 420);
    // Label sits on its own line above each bar, so answer text is never truncated.
    const rowH = 42, barH = 14, top = 4, right = 56, labelGap = 18;
    const H = top + rows.length * rowH + 22;
    const svg = svgEl('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: 'img',
      'aria-label': opts.ariaLabel || 'Bar chart' }, container);
    const plotX = 1, plotW = W - plotX - right;
    const sx = v => plotX + (v / opts.max) * plotW;

    const ticks = opts.ticks || [0, 0.25, 0.5, 0.75, 1].map(t => t * opts.max);
    for (const t of ticks) {
      svgEl('line', { x1: sx(t), x2: sx(t), y1: top + labelGap - 4, y2: H - 20, class: t === 0 ? 'axis' : 'grid' }, svg);
      svgEl('text', { x: sx(t), y: H - 6, class: 'tick', 'text-anchor': t === 0 ? 'start' : 'middle', text: opts.tickFormat ? opts.tickFormat(t) : opts.format(t) }, svg);
    }
    rows.forEach((r, i) => {
      const y = top + i * rowH + labelGap;
      const g = svgEl('g', { class: 'mark', tabindex: 0, role: 'listitem',
        'aria-label': `${r.label}: ${opts.format(r.value)}${r.count != null ? ` (${r.count} of ${r.n})` : ''}` }, svg);
      const lab = svgEl('text', { x: plotX, y: y - 5, class: 'label' }, g);
      lab.textContent = truncate(r.label, W - 8);
      svgEl('path', { d: hBarPath(plotX, y, Math.max(0, sx(r.value) - plotX), barH, 4), style: { fill: r.color || opts.color } }, g);
      let tipX = sx(r.value);
      if (opts.ci && r.lo != null) {
        svgEl('line', { x1: sx(r.lo), x2: sx(r.hi), y1: y + barH / 2, y2: y + barH / 2, class: 'whisker' }, g);
        svgEl('line', { x1: sx(r.lo), x2: sx(r.lo), y1: y + 4, y2: y + barH - 4, class: 'whisker' }, g);
        svgEl('line', { x1: sx(r.hi), x2: sx(r.hi), y1: y + 4, y2: y + barH - 4, class: 'whisker' }, g);
        tipX = Math.max(tipX, sx(r.hi));
      }
      svgEl('text', { x: tipX + 6, y: y + barH / 2 + 4, class: 'value', text: opts.format(r.value) }, g);
      // hit target: whole row
      svgEl('rect', { x: 0, y: top + i * rowH, width: W, height: rowH, class: 'hit' }, g);
      const tipRows = () => {
        const out = [{ value: opts.format(r.value), label: r.count != null ? `${r.count} of ${r.n} respondents` : (r.note || '') }];
        if (opts.ci && r.lo != null) out.push({ value: `${opts.format(r.lo)} – ${opts.format(r.hi)}`, label: opts.ciLabel || '95% CI (Wilson)' });
        return out;
      };
      g.addEventListener('pointermove', e => tooltip(e, tipRows(), r.label));
      g.addEventListener('pointerleave', hideTip);
      g.addEventListener('focus', () => focusTip(g, tipRows(), r.label));
      g.addEventListener('blur', hideTip);
    });
    return svg;
  }

  function truncate(text, px) {
    const maxChars = Math.floor(px / 6.6);
    return text.length > maxChars ? text.slice(0, maxChars - 1) + '…' : text;
  }

  // ---------------------------------------------------------------- line chart with crosshair
  function line(container, series, opts) {
    opts = Object.assign({ format: v => v.toFixed(1), xLabel: 'Day' }, opts);
    clear(container);
    const W = Math.max(300, container.clientWidth || 600), H = opts.height || 240;
    const m = { l: 44, r: 16, t: 12, b: 30 };
    const svg = svgEl('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': opts.ariaLabel || 'Line chart' }, container);
    const n = series[0].values.length;
    const ymaxRaw = Math.max(1, ...series.flatMap(s => s.values));
    const step = niceStep(ymaxRaw / 4), ymax = Math.ceil(ymaxRaw / step) * step;
    const sx = i => m.l + (n <= 1 ? 0 : (i / (n - 1)) * (W - m.l - m.r));
    const sy = v => H - m.b - (v / ymax) * (H - m.t - m.b);
    for (let t = 0; t <= ymax + 1e-9; t += step) {
      svgEl('line', { x1: m.l, x2: W - m.r, y1: sy(t), y2: sy(t), class: t === 0 ? 'axis' : 'grid' }, svg);
      svgEl('text', { x: m.l - 6, y: sy(t) + 4, class: 'tick', 'text-anchor': 'end', text: fmtTick(t) }, svg);
    }
    const xstep = Math.max(1, niceStep(n / 6));
    const labelW = opts.xLabel.length * 7 + 12;
    for (let i = 0; i < n; i += xstep) {
      if (sx(i) > W - m.r - labelW) break;   // keep clear of the axis title
      svgEl('text', { x: sx(i), y: H - 10, class: 'tick', 'text-anchor': 'middle', text: String(i + 1) }, svg);
    }
    svgEl('text', { x: W - m.r, y: H - 10, class: 'tick', 'text-anchor': 'end', text: opts.xLabel }, svg);
    for (const s of series) {
      const d = s.values.map((v, i) => `${i ? 'L' : 'M'}${sx(i).toFixed(1)},${sy(v).toFixed(1)}`).join(' ');
      svgEl('path', { d, class: 'series-line', style: { stroke: s.color } }, svg);
    }
    const cross = svgEl('line', { y1: m.t, y2: H - m.b, class: 'crosshair', style: { display: 'none' } }, svg);
    const dots = series.map(s => svgEl('circle', { r: 4, class: 'dot', style: { fill: s.color, display: 'none' } }, svg));
    const hit = svgEl('rect', { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, class: 'hit', tabindex: 0 }, svg);
    let focusIdx = 0;
    const showAt = (i, evt) => {
      i = Math.max(0, Math.min(n - 1, i));
      cross.setAttribute('x1', sx(i)); cross.setAttribute('x2', sx(i)); cross.style.display = '';
      series.forEach((s, k) => { dots[k].setAttribute('cx', sx(i)); dots[k].setAttribute('cy', sy(s.values[i])); dots[k].style.display = ''; });
      const rows = series.map(s => ({ value: opts.format(s.values[i]), label: s.name, color: s.color }));
      if (evt) tooltip(evt, rows, `${opts.xLabel} ${i + 1}`); else focusTip(hit, rows, `${opts.xLabel} ${i + 1}`);
    };
    const hide = () => { cross.style.display = 'none'; dots.forEach(d => d.style.display = 'none'); hideTip(); };
    hit.addEventListener('pointermove', e => {
      const b = svg.getBoundingClientRect();
      const x = (e.clientX - b.left) * (W / b.width);
      showAt(Math.round(((x - m.l) / (W - m.l - m.r)) * (n - 1)), e);
    });
    hit.addEventListener('pointerleave', hide);
    hit.addEventListener('blur', hide);
    hit.addEventListener('keydown', e => {
      if (e.key === 'ArrowRight') focusIdx = Math.min(n - 1, focusIdx + 1);
      else if (e.key === 'ArrowLeft') focusIdx = Math.max(0, focusIdx - 1);
      else return;
      e.preventDefault(); showAt(focusIdx);
    });
    return svg;
  }
  function niceStep(raw) {
    if (raw <= 0) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / p;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
  }
  function fmtTick(v) { return v >= 10000 ? (v / 1000) + 'K' : Number(v.toFixed(2)).toLocaleString(); }

  // ---------------------------------------------------------------- tall segmented bar (one whole split into parts)
  function segbar(container, parts, opts) {
    opts = opts || {};
    clear(container);
    const total = parts.reduce((a, p) => a + p.value, 0) || 1;
    const bar = el('div', { class: 'segbar', role: 'img', 'aria-label': opts.ariaLabel || 'Share breakdown' }, container);
    for (const p of parts) {
      if (p.value <= 0) continue;
      const share = p.value / total;
      const seg = el('div', { class: 'seg', tabindex: 0, style: { flexGrow: String(share), background: p.color } }, bar);
      const label = Math.round(share * 100) + '%';
      const txt = el('span', { text: label, class: p.dark ? 'on-light' : '' }, seg);
      requestAnimationFrame(() => { if (txt.offsetWidth + 12 > seg.offsetWidth) txt.style.visibility = 'hidden'; });
      const rows = () => [{ value: label, label: `${Math.round(p.value).toLocaleString()} ${opts.unit || ''}` }];
      seg.addEventListener('pointermove', e => tooltip(e, rows(), p.label));
      seg.addEventListener('pointerleave', hideTip);
      seg.addEventListener('focus', () => focusTip(seg, rows(), p.label));
      seg.addEventListener('blur', hideTip);
    }
    legend(container, parts.map(p => ({ label: p.label, color: p.color })));
  }

  function legend(container, items, shape) {
    const lg = el('div', { class: 'legend' }, container);
    for (const it of items) {
      const row = el('span', { class: 'legend-item' }, lg);
      el('span', { class: 'swatch ' + (it.shape || shape || 'rect'), style: { background: it.color } }, row);
      el('span', { text: it.label }, row);
    }
    return lg;
  }

  function table(container, headers, rows) {
    const t = el('table', { class: 'data-table' }, container);
    const tr = el('tr', {}, el('thead', {}, t));
    headers.forEach(h => el('th', { text: h }, tr));
    const tb = el('tbody', {}, t);
    rows.forEach(r => { const row = el('tr', {}, tb); r.forEach(c => el('td', { text: String(c) }, row)); });
    return t;
  }

  root.Charts = { hbar, line, segbar, legend, table, tooltip, hideTip, focusTip, svgEl, el, clear };
})(window);
