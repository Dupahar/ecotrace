/* EcoTrace dashboard — wires survey data, simulation engine and charts together. */
(function () {
  'use strict';
  const { el, clear, hbar, line, segbar, legend, table, tooltip, hideTip, svgEl } = window.Charts;
  const D = window.ECOTRACE_DATA;
  const Sim = window.EcoSim;

  const COLORS = { doorstep: 'var(--series-1)', dropoff: 'var(--series-2)', none: 'var(--neutral-mark)', faint: 'var(--faint-mark)' };
  const pct = v => (v * 100).toFixed(1) + '%';
  const pct0 = v => Math.round(v * 100) + '%';
  const int = v => Math.round(v).toLocaleString();
  const one = v => v.toFixed(1);
  const $ = id => document.getElementById(id);

  if (!D || !D.records || !D.records.length) {
    document.body.textContent = 'No survey data found. Run: python pipeline/build_data.py "<survey export>.xlsx"';
    return;
  }

  // ------------------------------------------------------------------ helpers
  function wilson(k, n) {
    if (!n) return [0, 0];
    const z = 1.96, p = k / n, d = 1 + z * z / n;
    const c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d;
    return [Math.max(0, c - h), Math.min(1, c + h)];
  }
  const share = (key, labels) => {
    const s = D.summary[key];
    const k = s.rows.filter(r => labels.includes(r.label)).reduce((a, r) => a + r.count, 0);
    const [lo, hi] = wilson(k, s.answered);
    return { k, n: s.answered, p: s.answered ? k / s.answered : 0, lo, hi };
  };
  function card(parent, title, sub, cls) {
    const c = el('section', { class: 'card ' + (cls || '') }, parent);
    el('h3', { text: title }, c);
    if (sub) el('p', { class: 'sub', text: sub }, c);
    return c;
  }
  function tile(parent, label, value, note, hero) {
    const t = el('div', { class: 'tile' + (hero ? ' hero' : '') }, parent);
    el('div', { class: 'tile-label', text: label }, t);
    el('div', { class: 'tile-value', text: value }, t);
    if (note) el('div', { class: 'tile-note', text: note }, t);
    return t;
  }
  const redraws = [];
  function onResize(fn) { redraws.push(fn); fn(); }
  let rt;
  window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => redraws.forEach(f => f()), 150); });

  // ------------------------------------------------------------------ header / tabs / theme
  const m = D.meta;
  $('data-basis').textContent =
    `Survey: ${m.n} responses of ${m.target_n} target · ${m.first_response.slice(0, 10)} to ${m.last_response.slice(0, 10)} · ${m.source_file}`;
  $('early-n').textContent = m.n;
  $('early-target').textContent = m.target_n;

  const tabs = Array.from(document.querySelectorAll('[role=tab]'));
  function selectTab(t) {
    tabs.forEach(x => { x.setAttribute('aria-selected', x === t); $(x.getAttribute('aria-controls')).hidden = x !== t; });
    history.replaceState(null, '', '#' + t.getAttribute('aria-controls').replace('tab-', ''));
    redraws.forEach(f => f());
  }
  tabs.forEach(t => t.addEventListener('click', () => selectTab(t)));
  $('theme').addEventListener('click', () => {
    const root = document.documentElement;
    const dark = root.dataset.theme === 'dark' ||
      (!root.dataset.theme && window.matchMedia('(prefers-color-scheme: dark)').matches);
    root.dataset.theme = dark ? 'light' : 'dark';
  });

  // ================================================================== 1. SURVEY INSIGHTS
  function renderSurvey() {
    const host = $('tab-survey'); clear(host);
    const tiles = el('div', { class: 'tiles' }, host);
    const ci = s => `${s.k} of ${s.n} · 95% CI ${pct0(s.lo)}–${pct0(s.hi)}`;
    tile(tiles, 'Responses collected', `${m.n} / ${m.target_n}`, `${pct0(m.n / m.target_n)} of target sample`, true);
    const keep = share('habits', ['Keep them at home']);
    tile(tiles, 'Keep old devices at home', pct0(keep.p), ci(keep));
    const door = share('channel', ['Free doorstep pickup']);
    tile(tiles, 'Prefer free doorstep pickup', pct0(door.p), ci(door));
    const will = share('willingness', ['Definitely yes', 'Probably yes']);
    tile(tiles, 'Would use a free authorised service', pct0(will.p), ci(will));

    const grid = el('div', { class: 'grid' }, host);
    const order = ['stored', 'habits', 'barrier', 'motivators', 'channel', 'distance', 'willingness', 'familiarity', 'features', 'owned', 'age'];
    for (const key of order) {
      const s = D.summary[key];
      if (!s) continue;
      const sub = `Share of ${s.answered} respondents · whiskers = 95% CI (Wilson)` +
        (s.multi ? ' · multi-select, shares sum past 100%' : '');
      const c = card(grid, s.question, sub);
      const holder = el('div', { class: 'chart' }, c);
      const rows = s.rows.map(r => ({ label: r.label, value: r.share, lo: r.ci_low, hi: r.ci_high, count: r.count, n: s.answered }));
      onResize(() => hbar(holder, rows, { ariaLabel: s.question }));
      const det = el('details', {}, c);
      el('summary', { text: 'Table view' }, det);
      table(det, ['Answer', 'Count', 'Share', '95% CI'], s.rows.map(r => [r.label, r.count, pct(r.share), `${pct(r.ci_low)} – ${pct(r.ci_high)}`]));
    }

    const q = card(grid, 'Data quality checks', `${D.quality.length} flags raised by the pipeline`, 'wide');
    if (D.quality.length) table(q, ['Respondent', 'Field', 'Issue'], D.quality.map(x => [x.id, x.field, x.issue]));
    else el('p', { text: 'No issues found.' }, q);
    const p = card(grid, 'Responses by PIN code', 'As entered by respondents; locations not geocoded in this PoC');
    table(p, ['PIN code', 'Responses'], D.pins.map(x => [x.pin, x.count]));
  }

  // ================================================================== 2. DIGITAL TWIN
  const params = Sim.mergeParams(JSON.parse(JSON.stringify(Sim.DEFAULTS)));
  let lastResult = null;

  const CONTROLS = [
    { group: 'Collection network' },
    { key: 'centres', label: 'Drop-off centres', type: 'range', min: 0, max: 12, step: 1 },
    { key: 'placement', label: 'Centre placement', type: 'select', options: [['kmeans', 'Optimised (k-means on households)'], ['random', 'Random sites']] },
    { key: 'doorstep', label: 'Free doorstep pickup', type: 'check' },
    { key: 'vans', label: 'Pickup vans', type: 'range', min: 1, max: 10, step: 1, needs: 'doorstep' },
    { key: 'pickupsPerVanDay', label: 'Pickups per van per day', type: 'range', min: 4, max: 40, step: 1, needs: 'doorstep' },
    { group: 'Incentives & communication' },
    { key: 'cash', label: 'Instant cash / UPI payment', type: 'check' },
    { key: 'dataDeletion', label: 'Certified data deletion', type: 'check' },
    { key: 'exchange', label: 'Exchange offers / discounts', type: 'check' },
    { key: 'awareness', label: 'Awareness campaign', type: 'check' },
    { group: 'Simulation' },
    { key: 'households', label: 'Households simulated', type: 'select', options: [[500, '500'], [1000, '1,000'], [2000, '2,000'], [5000, '5,000']] },
    { key: 'horizonDays', label: 'Horizon (days)', type: 'select', options: [[30, '30'], [60, '60'], [90, '90'], [180, '180']] },
    { key: 'runs', label: 'Monte Carlo runs', type: 'select', options: [[5, '5'], [10, '10'], [20, '20'], [50, '50']] },
    { key: 'seed', label: 'Random seed', type: 'number', min: 1, max: 99999 },
  ];
  const inputs = {};

  function buildControls() {
    const host = $('controls'); clear(host);
    for (const c of CONTROLS) {
      if (c.group) { el('h4', { text: c.group }, host); continue; }
      const row = el('label', { class: 'ctl ctl-' + c.type }, host);
      let input;
      if (c.type === 'check') {
        input = el('input', { type: 'checkbox' }, row);
        el('span', { text: c.label }, row);
      } else {
        const head = el('span', { class: 'ctl-head' }, row);
        el('span', { text: c.label }, head);
        const out = el('output', {}, head);
        if (c.type === 'range') {
          input = el('input', { type: 'range', min: c.min, max: c.max, step: c.step }, row);
          input.addEventListener('input', () => { out.textContent = input.value; });
        } else if (c.type === 'select') {
          input = el('select', {}, row);
          c.options.forEach(([v, t]) => el('option', { value: v, text: t }, input));
        } else {
          input = el('input', { type: 'number', min: c.min, max: c.max }, row);
        }
        input._out = out;
      }
      inputs[c.key] = input;
      input.addEventListener(c.type === 'range' ? 'input' : 'change', () => { readControls(); schedule(); });
    }
    syncControls();
  }
  function syncControls() {
    for (const c of CONTROLS) {
      if (c.group) continue;
      const i = inputs[c.key];
      if (c.type === 'check') i.checked = !!params[c.key];
      else { i.value = params[c.key]; if (i._out) i._out.textContent = c.type === 'range' ? params[c.key] : ''; }
      if (c.needs) i.closest('label').classList.toggle('disabled', !params[c.needs]);
      if (c.needs) i.disabled = !params[c.needs];
    }
  }
  function readControls() {
    for (const c of CONTROLS) {
      if (c.group) continue;
      const i = inputs[c.key];
      if (c.type === 'check') params[c.key] = i.checked;
      else if (c.key === 'placement') params[c.key] = i.value;
      else { const v = Number(i.value); params[c.key] = Math.max(c.min != null ? c.min : 1, isFinite(v) ? Math.round(v) : 1); }
    }
    syncControls();
  }

  let timer;
  function schedule() { clearTimeout(timer); $('twin-results').classList.add('stale'); timer = setTimeout(runSim, 120); }

  function runSim() {
    const t0 = performance.now();
    lastResult = Sim.simulate(params, D.records);
    $('twin-results').classList.remove('stale');
    $('run-info').textContent = `${lastResult.runs} runs × ${params.households.toLocaleString()} households × ${params.horizonDays} days · ${Math.round(performance.now() - t0)} ms`;
    renderTwin();
  }

  const range = s => `P5–P95 across runs: ${s.p5Fmt} – ${s.p95Fmt}`;
  function statFmt(s, f) { return Object.assign({}, s, { meanFmt: f(s.mean), p5Fmt: f(s.p5), p95Fmt: f(s.p95) }); }

  function renderTwin() {
    const r = lastResult, S = r.stats;
    const tiles = $('twin-tiles'); clear(tiles);
    const devs = statFmt(S.devicesCollected, int);
    tile(tiles, `Devices collected in ${params.horizonDays} days`, devs.meanFmt, range(devs), true);
    const part = statFmt(S.participationRate, pct);
    tile(tiles, 'Household participation', part.meanFmt, range(part) + ' · households with stored devices');
    const rec = statFmt(S.recoveryRate, pct);
    tile(tiles, 'Stored devices recovered', rec.meanFmt, range(rec));
    if (params.doorstep) {
      const w = statFmt(S.meanWaitDays, one);
      tile(tiles, 'Mean doorstep wait (days)', w.meanFmt, range(w) + ` · P90 ${one(S.p90WaitDays.mean)} days`);
      const c = statFmt(S.cancelled, int);
      tile(tiles, 'Pickup requests cancelled', c.meanFmt, range(c) + ` · patience ${params.assumptions.patienceDays} days`);
      const k = statFmt(S.fleetKmPerDevice, one);
      tile(tiles, 'Fleet km per device (doorstep)', k.meanFmt, range(k));
    }
    if (params.centres > 0) {
      const ck = statFmt(S.consumerKm, int);
      tile(tiles, 'Consumer travel km (drop-off, round trip)', ck.meanFmt, range(ck));
    }

    // Fate of stored devices
    const fate = $('fate'); clear(fate);
    const notCollected = Math.max(0, S.storedDevices.mean - S.devicesCollected.mean);
    segbar(fate, [
      { label: 'Collected by doorstep pickup', value: S.devicesDoorstep.mean, color: COLORS.doorstep },
      { label: 'Collected at drop-off centres', value: S.devicesDropoff.mean, color: COLORS.dropoff },
      { label: 'Still stored at home', value: notCollected, color: COLORS.none, dark: true },
    ], { unit: 'devices (mean of runs)', ariaLabel: 'Where stored devices end up' });

    // Why households were not collected
    const why = $('why');
    const whyRows = [
      { label: 'No accessible channel', value: S.noAccess.mean, lo: S.noAccess.p5, hi: S.noAccess.p95, note: 'Nearest centre beyond stated travel distance, no doorstep service' },
      { label: 'Declined (chose not to)', value: S.declined.mean, lo: S.declined.p5, hi: S.declined.p95, note: 'Probability from stated willingness + scenario lifts' },
      { label: 'Cancelled: waited too long', value: S.cancelled.mean, lo: S.cancelled.p5, hi: S.cancelled.p95, note: 'Doorstep request exceeded patience' },
      { label: 'Still in queue at end', value: S.backlog.mean, lo: S.backlog.p5, hi: S.backlog.p95, note: 'Unserved doorstep backlog' },
    ];
    const maxWhy = Math.max(1, ...whyRows.map(x => x.hi));
    const step = niceTick(maxWhy / 4);
    const whyMax = Math.ceil(maxWhy / step) * step;
    onResizeOnce('why', () => hbar(why, whyRows, { max: whyMax, format: int, ciLabel: 'P5–P95 across runs', color: COLORS.none,
      ticks: [0, 1, 2, 3, 4].map(i => i * whyMax / 4), tickFormat: v => int(v), ariaLabel: 'Households not collected, by reason' }));

    // Daily flows (devices) and queue — separate charts, one axis each
    const daily = $('daily');
    onResizeOnce('daily', () => {
      clear(daily);
      const holder = el('div', {}, daily);
      line(holder, [
        { name: 'Doorstep pickup', values: r.daily.doorstep, color: COLORS.doorstep },
        { name: 'Drop-off centres', values: r.daily.dropoff, color: COLORS.dropoff },
      ], { format: v => one(v) + ' devices', ariaLabel: 'Devices collected per day by channel' });
      legend(daily, [{ label: 'Doorstep pickup', color: COLORS.doorstep, shape: 'line' }, { label: 'Drop-off centres', color: COLORS.dropoff, shape: 'line' }]);
    });
    const queue = $('queue');
    $('queue-card').hidden = !params.doorstep;
    if (params.doorstep) onResizeOnce('queue', () => line(queue, [{ name: 'Requests waiting', values: r.daily.queue, color: COLORS.doorstep }],
      { format: v => one(v) + ' requests', height: 180, ariaLabel: 'Doorstep queue length per day' }));

    onResizeOnce('map', () => renderMap(r.sample));
  }
  const once = {};
  function onResizeOnce(id, fn) { if (!once[id]) { once[id] = true; redraws.push(() => once[id + 'fn']()); } once[id + 'fn'] = fn; fn(); }
  function niceTick(raw) {
    if (raw <= 0) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / p;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
  }

  // ------------------------------------------------------------------ network map (synthetic geography)
  function renderMap(sample) {
    const host = $('map'); clear(host);
    const A = params.assumptions;
    const size = Math.min(560, Math.max(280, host.clientWidth || 480));
    const pad = 10, k = (size - 2 * pad) / A.areaKm;
    const X = v => pad + v * k, Y = v => pad + v * k;
    const svg = svgEl('svg', { width: size, height: size, viewBox: `0 0 ${size} ${size}`, role: 'img',
      'aria-label': 'Map of simulated households, collection centres and depot (synthetic area)' }, host);
    svgEl('rect', { x: pad, y: pad, width: size - 2 * pad, height: size - 2 * pad, class: 'map-bg' }, svg);
    for (let g = 1; g < A.areaKm; g++) {
      svgEl('line', { x1: X(g), x2: X(g), y1: pad, y2: size - pad, class: 'grid' }, svg);
      svgEl('line', { y1: Y(g), y2: Y(g), x1: pad, x2: size - pad, class: 'grid' }, svg);
    }
    const colorOf = h => h.outcome === 'doorstep' ? COLORS.doorstep : h.outcome === 'dropoff' ? COLORS.dropoff
      : h.outcome === 'no-devices' ? COLORS.faint : COLORS.none;
    // draw not-collected first so collected households sit on top
    const orderRank = h => (h.outcome === 'doorstep' || h.outcome === 'dropoff') ? 2 : h.outcome === 'no-devices' ? 0 : 1;
    const hh = sample.households.slice().sort((a, b) => orderRank(a) - orderRank(b));
    const r = params.households > 2500 ? 1.8 : 2.6;
    for (const h of hh) svgEl('circle', { cx: X(h.x), cy: Y(h.y), r, class: 'hh', style: { fill: colorOf(h) } }, svg);
    // service radius rings (1 km road distance) around centres
    for (const c of sample.centres) {
      svgEl('circle', { cx: X(c.x), cy: Y(c.y), r: (A.nearbyKm / A.roadFactor) * k, class: 'ring' }, svg);
    }
    for (const c of sample.centres) {
      svgEl('rect', { x: X(c.x) - 7, y: Y(c.y) - 7, width: 14, height: 14, rx: 3, class: 'centre' }, svg);
      svgEl('text', { x: X(c.x), y: Y(c.y) + 3.5, class: 'centre-label', 'text-anchor': 'middle', text: String(c.id) }, svg);
    }
    if (params.doorstep) {
      const d = sample.depot;
      svgEl('path', { d: `M${X(d.x)},${Y(d.y) - 9} L${X(d.x) + 9},${Y(d.y)} L${X(d.x)},${Y(d.y) + 9} L${X(d.x) - 9},${Y(d.y)} Z`, class: 'depot' }, svg);
    }
    svgEl('text', { x: size - pad - 4, y: size - pad - 6, class: 'tick', 'text-anchor': 'end', text: `${A.areaKm} × ${A.areaKm} km synthetic area · grid = 1 km` }, svg);

    // nearest-point hover
    svg.addEventListener('pointermove', e => {
      const b = svg.getBoundingClientRect();
      const px = (e.clientX - b.left) * (size / b.width), py = (e.clientY - b.top) * (size / b.height);
      for (const c of sample.centres) {
        if (Math.hypot(X(c.x) - px, Y(c.y) - py) < 12) {
          const served = sample.households.filter(h => h.outcome === 'dropoff' && h.centre === c.id);
          tooltip(e, [{ value: int(served.reduce((a, h) => a + h.devices, 0)), label: 'devices dropped off (sample run)' },
            { value: int(served.length), label: 'households' }], `Collection centre ${c.id}`);
          return;
        }
      }
      let best = null, bd = 12;
      for (const h of sample.households) { const d = Math.hypot(X(h.x) - px, Y(h.y) - py); if (d < bd) { bd = d; best = h; } }
      if (!best) return hideTip();
      const outcome = { doorstep: `Collected by doorstep pickup (waited ${best.waitDays} d)`, dropoff: `Dropped off at centre ${best.centre}`,
        'no-devices': 'No stored devices', 'no-access': 'No accessible channel', declined: 'Declined', cancelled: 'Cancelled after waiting', backlog: 'Still waiting at end' }[best.outcome];
      const rows = [
        { value: outcome, label: '' },
        { value: String(best.devices), label: 'devices stored' },
        { value: best.rec.willingness || '—', label: 'stated willingness' },
        { value: best.rec.distance || '—', label: `will travel (model: ≤ ${one(best.maxKm)} km)` },
        { value: isFinite(best.nearestKm) ? one(best.nearestKm) + ' km' : 'none', label: 'to nearest centre (road)' },
      ];
      if (best.p != null) rows.push({ value: pct0(best.p), label: 'participation probability' });
      tooltip(e, rows, `Household profile from respondent #${best.respondentId}`);
    });
    svg.addEventListener('pointerleave', hideTip);

    // legend with counts from the sample run (identity never colour-only)
    const cnt = o => sample.households.filter(h => o.includes(h.outcome)).length;
    const lg = $('map-legend'); clear(lg);
    legend(lg, [
      { label: `Collected by doorstep (${int(cnt(['doorstep']))})`, color: COLORS.doorstep, shape: 'dot' },
      { label: `Dropped off at centre (${int(cnt(['dropoff']))})`, color: COLORS.dropoff, shape: 'dot' },
      { label: `Not collected (${int(cnt(['no-access', 'declined', 'cancelled', 'backlog']))})`, color: COLORS.none, shape: 'dot' },
      { label: `No stored devices (${int(cnt(['no-devices']))})`, color: COLORS.faint, shape: 'dot' },
      { label: 'Collection centre (ring = 1 km road)', color: 'var(--text-primary)', shape: 'rect' },
    ].concat(params.doorstep ? [{ label: 'Van depot', color: 'var(--text-secondary)', shape: 'diamond' }] : []));
  }

  // ------------------------------------------------------------------ presets
  const PRESETS = [
    { name: 'A · Status quo: 3 centres', p: { centres: 3, doorstep: false, cash: false, dataDeletion: false, exchange: false, awareness: false } },
    { name: 'B · 6 optimised centres', p: { centres: 6, placement: 'kmeans', doorstep: false, cash: false, dataDeletion: false, exchange: false, awareness: false } },
    { name: 'C · 3 centres + doorstep (1 van)', p: { centres: 3, doorstep: true, vans: 1, pickupsPerVanDay: 10, cash: false, dataDeletion: false, exchange: false, awareness: false } },
    { name: 'D · C + cash + data deletion', p: { centres: 3, doorstep: true, vans: 1, pickupsPerVanDay: 10, cash: true, dataDeletion: true, exchange: false, awareness: false } },
    { name: 'E · D with 2 vans', p: { centres: 3, doorstep: true, vans: 2, pickupsPerVanDay: 10, cash: true, dataDeletion: true, exchange: false, awareness: false } },
  ];
  function buildPresets() {
    const host = $('presets'); clear(host);
    PRESETS.forEach(pr => {
      const b = el('button', { type: 'button', class: 'chip', text: pr.name }, host);
      b.addEventListener('click', () => { Object.assign(params, pr.p); syncControls(); runSim(); });
    });
  }

  // ================================================================== 3. COMPARE SCENARIOS
  let scenarios = [];
  try { scenarios = JSON.parse(localStorage.getItem('ecotrace-scenarios') || '[]'); } catch (e) { scenarios = []; }
  const persist = () => { try { localStorage.setItem('ecotrace-scenarios', JSON.stringify(scenarios)); } catch (e) { /* storage unavailable */ } };

  function describe(p) {
    const parts = [`${p.centres} centre${p.centres === 1 ? '' : 's'}${p.centres ? ` (${p.placement === 'kmeans' ? 'optimised' : 'random'})` : ''}`];
    if (p.doorstep) parts.push(`doorstep ${p.vans}×${p.pickupsPerVanDay}/day`);
    const inc = [['cash', 'cash'], ['dataDeletion', 'data deletion'], ['exchange', 'exchange'], ['awareness', 'awareness']].filter(([k]) => p[k]).map(([, l]) => l);
    if (inc.length) parts.push(inc.join(' + '));
    return parts.join(' · ');
  }
  function snapshot(name, res) {
    return { name, desc: describe(res.params), params: JSON.parse(JSON.stringify(res.params)), stats: res.stats, savedAt: new Date().toISOString() };
  }
  $('save-scenario').addEventListener('click', () => {
    if (!lastResult) return;
    const name = (prompt('Name this scenario', describe(params)) || '').trim();
    if (!name) return;
    scenarios.push(snapshot(name, lastResult)); persist(); renderCompare();
    $('save-status').textContent = `Saved “${name}”. ${scenarios.length} scenario(s) in Compare.`;
  });
  $('add-presets').addEventListener('click', () => {
    for (const pr of PRESETS) {
      const p = Sim.mergeParams(Object.assign(JSON.parse(JSON.stringify(params)), pr.p));
      scenarios.push(snapshot(pr.name, Sim.simulate(p, D.records)));
    }
    persist(); renderCompare();
  });
  $('clear-scenarios').addEventListener('click', () => { if (confirm('Remove all saved scenarios?')) { scenarios = []; persist(); renderCompare(); } });
  $('export-csv').addEventListener('click', () => {
    const keys = ['devicesCollected', 'participationRate', 'recoveryRate', 'meanWaitDays', 'cancelled', 'backlog', 'noAccess', 'declined', 'fleetKm', 'fleetKmPerDevice', 'consumerKm'];
    const head = ['scenario', 'description', 'households', 'horizonDays', 'runs', 'seed'].concat(keys.flatMap(k => [k + '_mean', k + '_p5', k + '_p95']));
    const esc = v => `"${String(v).replace(/"/g, '""')}"`;
    const lines = [head.join(',')].concat(scenarios.map(s => [esc(s.name), esc(s.desc), s.params.households, s.params.horizonDays, s.params.runs, s.params.seed]
      .concat(keys.flatMap(k => [s.stats[k].mean, s.stats[k].p5, s.stats[k].p95].map(v => +v.toFixed(4)))).join(',')));
    const blob = new Blob([lines.join('\n')], { type: 'text/csv' });
    const a = el('a', { href: URL.createObjectURL(blob), download: 'ecotrace_scenarios.csv' }, document.body);
    a.click(); a.remove();
  });

  function renderCompare() {
    const host = $('compare-body'); clear(host);
    if (!scenarios.length) {
      el('p', { class: 'empty', text: 'No scenarios saved yet. Use “Save scenario” on the Digital twin tab, or add the five preset scenarios.' }, host);
      return;
    }
    const grid = el('div', { class: 'grid' }, host);
    const metrics = [
      ['devicesCollected', 'Devices collected', int, null],
      ['participationRate', 'Household participation', pct, 1],
      ['meanWaitDays', 'Mean doorstep wait (days)', one, null],
      ['cancelled', 'Doorstep requests cancelled', int, null],
    ];
    for (const [key, title, f, fixedMax] of metrics) {
      const c = card(grid, title, 'Mean of runs · whiskers = P5–P95 across runs');
      const holder = el('div', { class: 'chart' }, c);
      const rows = scenarios.map(s => ({ label: s.name, value: s.stats[key].mean, lo: s.stats[key].p5, hi: s.stats[key].p95, note: s.desc }));
      const mx = fixedMax || (() => { const raw = Math.max(1e-9, ...rows.map(r => r.hi)); const st = niceTick(raw / 4); return Math.ceil(raw / st) * st; })();
      const fn = () => hbar(holder, rows, { max: mx, format: f, ciLabel: 'P5–P95 across runs', ticks: [0, 1, 2, 3, 4].map(i => i * mx / 4),
        tickFormat: fixedMax ? pct0 : (v => f(v)), ariaLabel: title + ' by scenario' });
      onResizeOnce('cmp-' + key, fn);
    }
    const t = card(host, 'All scenarios', 'Mean [P5 – P95] across Monte Carlo runs', 'wide');
    const rng = (s, k, f) => `${f(s.stats[k].mean)} [${f(s.stats[k].p5)} – ${f(s.stats[k].p95)}]`;
    const tbl = table(t, ['Scenario', 'Set-up', 'Devices collected', 'Participation', 'Recovery', 'Mean wait (d)', 'Cancelled', 'Fleet km / device', 'Consumer km', ''],
      scenarios.map(s => [s.name, s.desc, rng(s, 'devicesCollected', int), rng(s, 'participationRate', pct), rng(s, 'recoveryRate', pct),
        rng(s, 'meanWaitDays', one), rng(s, 'cancelled', int), rng(s, 'fleetKmPerDevice', one), rng(s, 'consumerKm', int), '']));
    Array.from(tbl.querySelectorAll('tbody tr')).forEach((tr, i) => {
      const b = el('button', { type: 'button', class: 'link', text: 'Remove' }, tr.lastChild);
      b.addEventListener('click', () => { scenarios.splice(i, 1); persist(); renderCompare(); });
    });
    el('p', { class: 'sub', text: 'Saved scenarios keep the assumptions in force when they were saved. Changing assumptions later does not re-run them.' }, t);
  }

  // ================================================================== 4. ASSUMPTIONS & METHOD
  const ASSUMPTION_INFO = {
    areaKm: ['Service area side (km)', 'Synthetic square area. Real geography (PIN-code centroids, road network) is not yet integrated.'],
    clusters: ['Residential clusters', 'Households are grouped into this many neighbourhoods.'],
    clusterShare: ['Share of households in clusters', 'Remainder spread uniformly across the area.'],
    clusterSpreadKm: ['Cluster spread (km, std-dev)', 'Size of each neighbourhood.'],
    roadFactor: ['Road / straight-line distance factor', 'Converts straight-line distance to road distance.'],
    liftPerMotivator: ['Lift per matched motivator', 'Relative increase in participation probability for each motivator the respondent chose that the scenario offers.'],
    barrierLift: ['Lift when main barrier is removed', 'Relative increase when the scenario addresses the respondent’s stated main barrier.'],
    maxP: ['Maximum participation probability', 'Cap after lifts are applied.'],
    doorstepPrefMaxKm: ['Max travel for “Prefer doorstep pickup” (km)', 'These respondents gave no distance. Strongly affects results when doorstep is off.'],
    unknownDistanceKm: ['Max travel for unparseable distance answers (km)', 'Fallback only.'],
    patienceDays: ['Doorstep patience (days)', 'Requests waiting longer are cancelled and not collected.'],
    nearbyKm: ['“Nearby” threshold (km, road)', 'Used for the “Nearby collection centres” motivator and the “too far away” barrier.'],
  };
  function renderAssumptions() {
    const host = $('tab-assumptions'); clear(host);
    const intro = card(host, 'How the Digital Twin works', null, 'wide');
    [
      `1. Each simulated household copies the answers of one real survey respondent, drawn at random with replacement (bootstrap) from the ${m.n} responses.`,
      '2. Households are placed in a synthetic service area. Drop-off centres are placed either by k-means (minimising squared distance to households that store devices) or at random.',
      '3. Each household picks a channel: doorstep pickup if offered and preferred (or if no centre is within its stated travel distance); otherwise the nearest centre if it is within its stated travel distance; otherwise it has no accessible channel.',
      '4. Participation probability = base probability for the stated willingness × (1 + lift × motivators matched + barrier lift if the main barrier is addressed), capped.',
      '5. Participants hand in all stored devices on a random day in the horizon. Doorstep requests join a first-in-first-out queue with fixed daily capacity (vans × pickups per van). Requests waiting longer than the patience limit are cancelled.',
      '6. Each day, vans run nearest-neighbour routes from a central depot; route km × road factor gives fleet km.',
      '7. The whole simulation is repeated with different random seeds (Monte Carlo); results show the mean and the 5th–95th percentile across runs.',
    ].forEach(t => el('p', { text: t }, intro));

    const ed = card(host, 'Assumptions (editable)', 'None of these values come from the survey. They are placeholders for the BBA team to replace with researched or measured values. Changes re-run the twin.', 'wide');
    const A = params.assumptions;
    const tb = el('table', { class: 'data-table' }, ed);
    const hr = el('tr', {}, el('thead', {}, tb));
    ['Assumption', 'Value', 'Default', 'Why it matters'].forEach(h => el('th', { text: h }, hr));
    const body = el('tbody', {}, tb);
    const addRow = (label, get, set, def, note) => {
      const tr = el('tr', {}, body);
      el('td', { text: label }, tr);
      const td = el('td', {}, tr);
      const inp = el('input', { type: 'number', step: 'any', value: get(), class: 'num' }, td);
      inp.addEventListener('change', () => { const v = Number(inp.value); if (isFinite(v) && v >= 0) { set(v); schedule(); } else inp.value = get(); });
      el('td', { text: String(def) }, tr);
      el('td', { text: note }, tr);
    };
    for (const k of Object.keys(ASSUMPTION_INFO)) {
      addRow(ASSUMPTION_INFO[k][0], () => A[k], v => { A[k] = k === 'clusters' ? Math.max(1, Math.round(v)) : v; }, Sim.DEFAULTS.assumptions[k], ASSUMPTION_INFO[k][1]);
    }
    for (const w of Object.keys(A.pWillingness)) {
      addRow(`P(participate | “${w}”)`, () => A.pWillingness[w], v => { A.pWillingness[w] = Math.min(1, v); },
        Sim.DEFAULTS.assumptions.pWillingness[w], 'Converts the stated-intention answer into a probability of actually handing devices in. Not measured; should be calibrated against observed collection data or cited literature.');
    }
    const reset = el('button', { type: 'button', class: 'btn', text: 'Reset assumptions to defaults' }, ed);
    reset.addEventListener('click', () => { params.assumptions = Sim.mergeParams({}).assumptions; renderAssumptions(); schedule(); });

    const map = card(host, 'How survey answers connect to scenario levers', 'Answers not listed have no modelled effect (e.g. “I may need them in the future”, “No particular reason”).', 'wide');
    table(map, ['Survey answer', 'Question', 'Scenario lever that addresses it'], [
      ['Instant cash / UPI payment', 'Motivator', 'Instant cash / UPI payment'],
      ['Free doorstep collection', 'Motivator', 'Free doorstep pickup'],
      ['Secure personal data deletion', 'Motivator', 'Certified data deletion'],
      ['Exchange offers or shopping discounts', 'Motivator', 'Exchange offers / discounts'],
      ['Environmental protection', 'Motivator', 'Awareness campaign'],
      ['Nearby collection centres', 'Motivator', 'A centre within the “nearby” threshold'],
      ['I am concerned about personal data', 'Main barrier', 'Certified data deletion'],
      ['I do not know where to recycle them', 'Main barrier', 'Awareness campaign'],
      ['They still have resale value', 'Main barrier', 'Cash or exchange offers'],
      ['Collection centres are too far away', 'Main barrier', 'Doorstep pickup or a nearby centre'],
      ['Stored devices: None / 1–2 / 3–5 / 6–10', 'Devices stored', 'Uniform random count within the range'],
      ['Stored devices: Not sure', 'Devices stored', `Assumed ${A.notSureDevices[0]}–${A.notSureDevices[1]}`],
      ['Distance: Within 1 km / 1–3 km', 'Travel distance', 'Upper bound used as maximum road km'],
    ]);

    const lim = card(host, 'Limitations — read before using any number', null, 'wide');
    [
      `Sample size: ${m.n} responses (target ${m.target_n}). Bootstrapping cannot add information the sample lacks; every result inherits its uncertainty and its bias (${pct0(share('age', ['18–24']).p)} aged 18–24; ${D.records.filter(r => /^18[02]/.test(r.pin)).length} of ${m.n} PIN codes start with 180 or 182).`,
      'Stated vs actual behaviour: the survey measures intentions. The willingness-to-probability conversion is an assumption, not a measurement.',
      'Incentive lifts are assumptions. The survey shows which incentives people say they want, not how much each one changes behaviour.',
      'Geography is synthetic. Distances, centre placement and van km do not describe any real locality.',
      'Not modelled: costs, recycler capacity, device weight/material value, carbon/environmental impact, seasonality, repeat participation, informal-sector (kabadiwala) competition.',
      'Outputs are for comparing scenarios against each other under the same assumptions. They are not forecasts.',
    ].forEach(t => el('p', { text: '• ' + t }, lim));
  }

  // ------------------------------------------------------------------ boot
  renderSurvey();
  buildControls();
  buildPresets();
  renderAssumptions();
  if (/[?&]demo=1/.test(location.search) && !scenarios.length) $('add-presets').click(); // demo: preload presets
  renderCompare();
  runSim();
  const initial = tabs.find(t => t.getAttribute('aria-controls') === 'tab-' + location.hash.slice(1));
  if (initial) selectTab(initial);
})();
