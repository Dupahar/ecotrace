/* EcoTrace Live Twin — application controller. */
(function () {
  'use strict';
  const D = window.ECOTRACE_DATA, T = window.TwinEngine, Svc = window.TwinServices, Charts = window.Charts, COL = window.TWIN_COLORS;
  const SA = window.TwinSensitivity;
  const $ = id => document.getElementById(id);
  const settings = Svc.loadSettings();
  const SPEEDS = [[1, '1 min/s'], [10, '10 min/s'], [30, '30 min/s'], [120, '2 h/s'], [360, '6 h/s']];
  const SCEN_COLORS = ['#efefef', COL.pending];   // chart colours for scenario A / B (legend always shown)

  const st = {
    playing: false, speed: 30, viewKind: '2d', views: [], engines: [], active: 0,
    anchors: [], excluded: [], provider: '', buildings: null, buildingsMeta: null, gen: null,
    heat: false, addCentre: false, pendingClick: null, pulses: [], lastSeq: [], lastVersion: [], lastStateDraw: 0,
    lastPanel: 0, routeStatus: 'not used yet', nextCentreId: 1,
    timeMode: 'sim', liveBase: 0, liveStartReal: 0,
    live: { ok: false, gps: new Map(), es: null, note: 'checking…' },
  };

  function el(tag, attrs, parent, text) {
    const e = document.createElement(tag);
    for (const k in attrs || {}) { if (k === 'class') e.className = attrs[k]; else if (k === 'style') Object.assign(e.style, attrs[k]); else e.setAttribute(k, attrs[k]); }
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  const clear = n => { while (n.firstChild) n.removeChild(n.firstChild); };
  const fmtClock = min => { const m = Math.floor(((min % 1440) + 1440) % 1440); return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); };
  const int = v => Math.round(v).toLocaleString();
  const eng = () => st.engines[st.active] || st.engines[0];

  if (!D || !D.records) { $('ov-text').textContent = 'Survey data not found. Run the pipeline in poc/ first (see README).'; return; }

  const overlay = (text, frac) => { $('overlay').hidden = false; $('ov-text').textContent = text; if (frac != null) $('ov-bar').style.width = Math.round(frac * 100) + '%'; };
  const hideOverlay = () => { $('overlay').hidden = true; };

  // ------------------------------------------------------------------ view callbacks (view -> its engine)
  const engineFor = view => st.engines[Math.max(0, st.views.indexOf(view))] || st.engines[0];
  const viewCallbacks = {
    onHousehold: (id, ll, view) => showProfile(engineFor(view), id, view),
    onCentreMove: (id, lon, lat, view) => { const e = engineFor(view); e.setCentres(e.centres.map(x => x.id === id ? { id, lon, lat } : x)); drawNetwork(); },
    onCentreRemove: (id, view) => { const e = engineFor(view); e.setCentres(e.centres.filter(x => x.id !== id)); drawNetwork(); },
    onDepotMove: (lon, lat, view) => engineFor(view).setDepot({ lon, lat }),
    onMapClick: (lon, lat, view) => {
      if (st.pendingClick) { const f = st.pendingClick; st.pendingClick = null; $('click-hint').hidden = true; f(lon, lat); return true; }
      if (st.addCentre && st.engines.length) {
        const e = engineFor(view);
        e.setCentres(e.centres.concat([{ id: st.nextCentreId++, lon, lat }]));
        drawNetwork(); setAddCentre(false); return true;
      }
      return false;
    },
    showFloatingPopup: node => { const fp = $('float-pop'); clear(fp); fp.appendChild(node); const x = el('button', { class: 'btn ghost' }, fp, 'Close'); x.style.marginTop = '8px'; x.onclick = () => { fp.hidden = true; }; fp.hidden = false; },
  };

  async function loadCesium() {
    if (window.Cesium) return;
    window.CESIUM_BASE_URL = 'https://cdn.jsdelivr.net/npm/cesium@1.147.0/Build/Cesium/';
    el('link', { rel: 'stylesheet', href: window.CESIUM_BASE_URL + 'Widgets/widgets.css' }, document.head);
    await new Promise((res, rej) => { const s = el('script', { src: window.CESIUM_BASE_URL + 'Cesium.js' }, document.head); s.onload = res; s.onerror = () => rej(new Error('Cesium failed to load')); });
  }

  async function setView(kind) {
    if (st.views.length && st.viewKind === kind) return;
    if (kind === '3d') { overlay('Loading 3D globe (CesiumJS)…'); try { await loadCesium(); } catch (e) { overlay('Could not load CesiumJS: ' + e.message); return; } }
    st.views.forEach(v => v.destroy()); st.views = [];
    ['map2d', 'map2dB', 'map3d'].forEach(id => { $(id).querySelectorAll('.maplibregl-map, .cesium-viewer').forEach(n => n.remove()); });
    $('map2d').hidden = kind === '3d'; $('map2dB').hidden = kind !== 'cmp'; $('map3d').hidden = kind !== '3d';
    $('stage').classList.toggle('split', kind === 'cmp'); $('float-pop').hidden = true;
    if (kind === '2d') st.views = [new window.View2D($('map2d'), settings, viewCallbacks)];
    else if (kind === '3d') st.views = [new window.View3D($('map3d'), settings, viewCallbacks)];
    else {
      st.views = [new window.View2D($('map2d'), settings, viewCallbacks, { compact: true }), new window.View2D($('map2dB'), settings, viewCallbacks, { compact: true })];
      const [a, b] = st.views;
      a.map.on('move', () => a.syncCamera(b)); b.map.on('move', () => b.syncCamera(a));
      el('span', { class: 'view-tag' }, $('map2dB'), 'B');
    }
    $('tag-a').hidden = kind !== 'cmp';
    st.viewKind = kind;
    for (const [id, k] of [['v2d', '2d'], ['v3d', '3d'], ['vcmp', 'cmp']]) { $(id).classList.toggle('on', k === kind); $(id).setAttribute('aria-checked', k === kind); }
    await Promise.all(st.views.map(v => v.ready));
    if (st.engines.length) { attachEngines(); hideOverlay(); }
    renderProvenance(); renderLegend();
  }
  function attachEngines() {
    st.views.forEach((v, i) => {
      const e = st.engines[i] || st.engines[0];
      if (st.buildings) v.setBuildings(st.buildings, e.hh, st.anchors);
      v.setHouseholds(e.hh); v.setCentres(e.centres); v.setDepot(e.depot); v.setHeatmap(st.heat); v.fit(st.anchors);
      v.setGpsVans(Array.from(st.live.gps.values()));
    });
    st.lastVersion = st.engines.map(() => -1);
  }
  function drawNetwork() { st.views.forEach((v, i) => { const e = st.engines[i] || st.engines[0]; if (e) v.setCentres(e.centres); }); }

  // ------------------------------------------------------------------ data loading
  async function loadJSON(url) { try { const r = await fetch(url); return r.ok ? r.json() : null; } catch (e) { return null; } }
  async function loadBuildings() {
    const j = await loadJSON('data/buildings.json');
    if (!j || !j.b) return null;
    const n = j.b.length / 4, B = { lon: new Float64Array(n), lat: new Float64Array(n), area: new Float32Array(n) };
    for (let i = 0; i < n; i++) { B.lon[i] = j.b[4 * i] / 1e5; B.lat[i] = j.b[4 * i + 1] / 1e5; B.area[i] = j.b[4 * i + 2]; }
    st.buildingsMeta = j.meta;
    return B;
  }

  async function boot() {
    buildControls();
    await setView('2d');
    overlay('Loading service area and building footprints…', 0.1);
    const [pre, B] = await Promise.all([loadJSON('data/anchors.json'), loadBuildings()]);
    st.buildings = B;
    if (pre && pre.anchors && pre.anchors.length && settings.geocoder !== 'off') {
      st.anchors = pre.anchors; st.excluded = pre.excluded || []; st.provider = pre.provider || 'pipeline';
    } else {
      overlay(`Locating the survey's ${D.pins.length} PIN codes (${Svc.geocoderName(settings)})…`, 0);
      let res;
      try { res = await Svc.resolveAnchors(D.pins, settings, (i, n, pin) => overlay(`Geocoding PIN ${pin} (${i + 1}/${n})…`, (i + 1) / n)); }
      catch (e) { res = { anchors: [], excluded: [], provider: 'error' }; }
      st.excluded = res.excluded; st.provider = res.provider; st.anchors = res.anchors;
    }
    if (!st.anchors.length) {
      hideOverlay();
      $('click-hint').textContent = 'PIN codes could not be located. Click the map to place the centre of the service area.';
      $('click-hint').hidden = false;
      st.pendingClick = (lon, lat) => { st.anchors = [{ pin: 'map click', lon, lat, weight: 1, label: 'Chosen on map', source: 'manual' }]; startTwin(); };
      return;
    }
    startTwin();
    connectLive();
  }

  function makeEngine(levers, centres, depot, external) {
    const router = Svc.makeRouter(settings, (s, msg, gaveUp) => {
      st.routeStatus = s === 'ok' ? 'road routes OK' : s === 'routing' ? 'requesting road route…' : `error (${msg})${gaveUp ? ' — switched to straight lines' : ''}`;
    });
    return new T.Engine({ households: st.gen.households, projection: st.gen.projection, centres, depot, router: router || undefined,
      levers, seed: +$('seed').value || 42, onExternal: external ? onExternal : null });
  }

  function startTwin(keepLevers) {
    overlay('Generating synthetic population on real buildings…', 1);
    const seed = Math.max(1, +$('seed').value || 42), n = +$('n-hh').value;
    st.gen = T.generateHouseholds(st.anchors, D.records, { seed, households: n, buildings: st.buildings });
    const k = Math.max(1, +$('k-centres').value || 3);
    const sites = T.optimiseSites(st.gen.households, k, seed).map((c, i) => ({ id: i + 1, lon: c.lon, lat: c.lat }));
    st.nextCentreId = sites.length + 1;
    const W = st.anchors.reduce((a, x) => a + x.weight, 0);
    const depot = { lon: st.anchors.reduce((a, x) => a + x.lon * x.weight, 0) / W, lat: st.anchors.reduce((a, x) => a + x.lat * x.weight, 0) / W };
    const leversA = keepLevers && st.engines[0] ? Object.assign({}, st.engines[0].L) : readLevers();
    const leversB = keepLevers && st.engines[1] ? Object.assign({}, st.engines[1].L) : Object.assign({}, leversA);
    st.engines = [makeEngine(leversA, sites, depot, true)];
    if (st.viewKind === 'cmp') st.engines.push(makeEngine(leversB, sites.map(c => Object.assign({}, c)), Object.assign({}, depot), false));
    st.lastSeq = st.engines.map(() => 0); st.pulses = []; clear($('feed'));
    // re-inject open real bookings so the new run knows about them
    for (const b of st.live.open || []) st.engines.forEach(e => e.injectBooking(b));
    if (st.timeMode === 'live') jumpToLiveClock();
    attachEngines(); setActive(0);
    hideOverlay(); renderProvenance(); renderLegend(); renderLivePanel();
    setPlaying(true);
  }

  // ------------------------------------------------------------------ live link (booking server)
  async function connectLive() {
    const h = await loadJSON('/api/health');
    if (!h || !h.ok) {
      st.live.ok = false; st.live.note = 'No booking server. Start it with: python twin/server.py';
      $('live').className = 'live off'; $('live').textContent = '● offline'; renderLivePanel(); return;
    }
    st.live.ok = true; st.live.note = 'connected';
    $('live').className = 'live on'; $('live').textContent = '● live';
    const list = (await loadJSON('/api/bookings')) || [];
    st.live.open = list.filter(b => b.status === 'pending' || b.status === 'assigned');
    st.live.history = list.length;
    for (const b of st.live.open) st.engines.forEach(e => { e.injectBooking(b); if ((b.assignedBy === 'driver' || b.assignedBy === 'ops')) e.externalUpdate(b.id, 'driver-assigned', b.van); });
    const vans = (await loadJSON('/api/vans')) || [];
    vans.forEach(v => st.live.gps.set(v.van, v));
    st.views.forEach(v => v.setGpsVans(vans));
    const es = new EventSource('/api/stream'); st.live.es = es;
    es.addEventListener('booking', ev => {
      const b = JSON.parse(ev.data);
      st.live.open = (st.live.open || []).filter(x => x.id !== b.id);
      if (b.status === 'pending' || b.status === 'assigned') st.live.open.push(b);
      if (b.status === 'pending') st.engines.forEach(e => e.injectBooking(b));
      else if (b.status === 'collected' || b.status === 'cancelled') st.engines.forEach(e => e.externalUpdate(b.id, b.status));
      else if (b.status === 'assigned' && (b.assignedBy === 'driver' || b.assignedBy === 'ops')) st.engines.forEach(e => e.externalUpdate(b.id, 'driver-assigned', b.van));
      renderLivePanel();
    });
    es.addEventListener('van', ev => { const v = JSON.parse(ev.data); st.live.gps.set(v.van, v); st.views.forEach(x => x.setGpsVans([v])); renderLivePanel(); });
    es.addEventListener('reset', () => {   // server data wiped: drop open real bookings and GPS vans from the twin too
      st.live.open = []; st.live.gps.clear();
      st.engines.forEach(e => e.hh.filter(h => h.real && (h.state === 'queued' || h.state === 'assigned')).forEach(h => e.externalUpdate(h.bookingId, 'cancelled')));
      st.views.forEach(v => v.clearGps && v.clearGps());
      renderLivePanel();
    });
    es.onerror = () => { $('live').className = 'live off'; $('live').textContent = '● reconnecting'; };
    es.onopen = () => { $('live').className = 'live on'; $('live').textContent = '● live'; };
    renderLivePanel();
  }
  function onExternal(h, status, info) {   // engine A dispatched / collected a real booking -> tell the server
    if (!st.live.ok) return;
    fetch('/api/bookings/' + encodeURIComponent(h.bookingId), { method: 'PATCH', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status, van: info && info.van, etaMin: info && info.etaMin, source: 'twin' }) }).catch(() => {});
  }
  function renderLivePanel() {
    const p = $('live-panel');
    const e = st.engines[0], k = e ? e.kpis() : null;
    const key = JSON.stringify([st.live.ok, st.live.note, k && [k.realBookings, k.realPending, k.realCollected], st.live.gps.size]);
    if (key === st.live.panelKey) return;   // only rebuild when something changed (keeps links clickable)
    st.live.panelKey = key; clear(p);
    el('div', {}, p, st.live.ok ? 'Booking server connected.' : st.live.note);
    if (st.live.ok) {
      const links = el('div', { class: 'row' }, p);
      const a1 = el('a', { href: 'book.html', target: '_blank', rel: 'noopener', class: 'btn' }, links, 'Open booking page');
      const a2 = el('a', { href: 'driver.html', target: '_blank', rel: 'noopener', class: 'btn' }, links, 'Open driver app');
      a1.style.flex = a2.style.flex = '1';
      if (k) el('div', {}, p, `Real bookings this run: ${k.realBookings} · open ${k.realPending} · collected ${k.realCollected}`);
      el('div', {}, p, `GPS vans reporting: ${st.live.gps.size}`);
      const rb = el('button', { class: 'btn ghost', type: 'button' }, p, 'Delete all demo bookings');
      rb.onclick = async () => {
        if (!confirm('Delete ALL bookings and van positions on the server?')) return;
        await fetch('/api/reset', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ confirm: 'RESET' }) });
      };
    }
  }

  // ------------------------------------------------------------------ time modes
  function jumpToLiveClock() {
    const d = new Date(), minuteOfDay = d.getHours() * 60 + d.getMinutes() + d.getSeconds() / 60;
    const e0 = st.engines[0];
    let target = Math.floor(e0.now / 1440) * 1440 + minuteOfDay;
    if (target < e0.now) target += 1440;
    overlay('Fast-forwarding the simulation to the current local time…', 1);
    const straight = T.straightRouter(T.BEHAVIOUR.roadFactor);
    st.engines.forEach(e => e.withRouter(straight, () => e.advance(target)));
    st.liveBase = target; st.liveStartReal = performance.now();
    hideOverlay();
  }
  function setTimeMode(mode) {
    st.timeMode = mode;
    $('mode-sim').classList.toggle('on', mode === 'sim'); $('mode-live').classList.toggle('on', mode === 'live');
    $('mode-sim').setAttribute('aria-checked', mode === 'sim'); $('mode-live').setAttribute('aria-checked', mode === 'live');
    $('speeds').classList.toggle('disabled', mode === 'live');
    if (mode === 'live' && st.engines.length) jumpToLiveClock();
  }

  // ------------------------------------------------------------------ controls
  function readLevers() {
    return { doorstep: $('lv-doorstep').checked, vans: +$('lv-vans').value, cash: $('lv-cash').checked,
      dataDeletion: $('lv-dataDeletion').checked, exchange: $('lv-exchange').checked, awareness: $('lv-awareness').checked };
  }
  function syncControls() {
    const L = eng() ? eng().L : T.DEFAULT_LEVERS;
    $('lv-doorstep').checked = !!L.doorstep; $('lv-vans').value = L.vans; $('o-vans').textContent = L.vans;
    ['cash', 'dataDeletion', 'exchange', 'awareness'].forEach(k => { $('lv-' + k).checked = !!L[k]; });
  }
  function setActive(i) {
    st.active = Math.min(i, st.engines.length - 1);
    $('scen-tabs').hidden = st.engines.length < 2;
    $('tab-a').classList.toggle('on', st.active === 0); $('tab-b').classList.toggle('on', st.active === 1);
    const name = st.engines.length > 1 ? (st.active ? 'B' : 'A') : '';
    $('scen-name').textContent = name; $('net-name').textContent = name;
    syncControls();
  }
  function setPlaying(on) { st.playing = on; $('play').textContent = on ? '❚❚' : '▶'; $('play').setAttribute('aria-label', on ? 'Pause' : 'Play'); }
  function setAddCentre(on) { st.addCentre = on; $('add-centre').setAttribute('aria-pressed', on); $('click-hint').hidden = !on; if (on) $('click-hint').textContent = 'Click the map to place a new drop-off centre' + (st.viewKind === 'cmp' ? ' (in A or B)' : ''); }

  function buildControls() {
    syncControls();
    ['doorstep', 'cash', 'dataDeletion', 'exchange', 'awareness'].forEach(k => $('lv-' + k).addEventListener('change', () => eng() && eng().setLevers(readLevers())));
    $('lv-vans').addEventListener('input', () => { $('o-vans').textContent = $('lv-vans').value; });
    $('lv-vans').addEventListener('change', () => eng() && eng().setLevers(readLevers()));
    SPEEDS.forEach(([v, label]) => {
      const b = el('button', { role: 'radio', 'aria-checked': v === st.speed, class: v === st.speed ? 'on' : '' }, $('speeds'), label);
      b.onclick = () => { if (st.timeMode === 'live') return; st.speed = v; Array.from($('speeds').children).forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-checked', x === b); }); };
    });
    $('play').onclick = () => setPlaying(!st.playing);
    $('v2d').onclick = async () => { const wasCmp = st.viewKind === 'cmp'; await setView('2d'); if (wasCmp) { st.engines = st.engines.slice(0, 1); setActive(0); attachEngines(); } };
    $('v3d').onclick = async () => { const wasCmp = st.viewKind === 'cmp'; await setView('3d'); if (wasCmp) { st.engines = st.engines.slice(0, 1); setActive(0); attachEngines(); } };
    $('vcmp').onclick = async () => { if (st.viewKind === 'cmp') return; await setView('cmp'); startTwin(true); };
    $('tab-a').onclick = () => setActive(0); $('tab-b').onclick = () => setActive(1);
    $('mode-sim').onclick = () => setTimeMode('sim'); $('mode-live').onclick = () => setTimeMode('live');
    $('optimise').onclick = () => {
      const e = eng(); if (!e) return;
      const k = Math.max(1, Math.min(15, +$('k-centres').value || 3));
      const sites = T.optimiseSites(e.hh.filter(h => !h.real), k, +$('seed').value || 42).map((c, i) => ({ id: i + 1, lon: c.lon, lat: c.lat }));
      st.nextCentreId = Math.max(st.nextCentreId, sites.length + 1);
      e.setCentres(sites); drawNetwork();
    };
    $('add-centre').onclick = () => setAddCentre(!st.addCentre);
    $('heat').onchange = () => { st.heat = $('heat').checked; st.views.forEach(v => v.setHeatmap(st.heat)); };
    $('restart').onclick = () => { if (st.anchors.length) startTwin(true); };
    document.addEventListener('keydown', e => { if (e.code === 'Space' && !/^(INPUT|SELECT|TEXTAREA|BUTTON|A)$/.test(document.activeElement.tagName)) { e.preventDefault(); setPlaying(!st.playing); } });

    // settings dialog
    const dlg = $('settings'), form = $('settings-form');
    $('open-settings').onclick = () => {
      for (const k of ['MAPBOX_TOKEN', 'CESIUM_ION_TOKEN', 'basemap', 'geocoder', 'routing', 'clusterRadiusKm']) form.elements[k].value = settings[k] != null ? settings[k] : '';
      dlg.showModal();
    };
    $('clear-cache').onclick = () => { Svc.clearCache(); $('clear-cache').textContent = 'Cache cleared'; };
    dlg.addEventListener('close', () => {
      if (dlg.returnValue !== 'save') return;
      const f = form.elements;
      Svc.saveSettings({ MAPBOX_TOKEN: f.MAPBOX_TOKEN.value.trim(), CESIUM_ION_TOKEN: f.CESIUM_ION_TOKEN.value.trim(), basemap: f.basemap.value,
        geocoder: f.geocoder.value, routing: f.routing.value, clusterRadiusKm: Math.max(5, +f.clusterRadiusKm.value || 40) });
      location.reload();
    });

    // sensitivity dialog
    for (const [k, m] of Object.entries(SA.METRICS)) el('option', { value: k }, $('sens-metric'), m.label);
    $('sens-n').textContent = String(D.meta.n);   // live survey count, never hard-coded
    $('open-sens').onclick = () => $('sens').showModal();
    $('sens-close').onclick = () => $('sens').close();
    $('sens-run').onclick = runSensitivity;
    $('sens-metric').onchange = () => { if (st.sens) drawTornado(st.sens); };
  }

  // ------------------------------------------------------------------ sensitivity analysis (Web Worker)
  function runSensitivity() {
    const e = st.engines[0];
    if (!e) return;
    $('sens-run').disabled = true; $('sens-status').textContent = 'Starting…';
    const w = new Worker('sensitivity-worker.js');
    w.onmessage = ev => {
      const m = ev.data;
      if (m.type === 'progress') $('sens-status').textContent = `Running simulations… ${m.done}/${m.total}`;
      else if (m.type === 'result') { st.sens = m.result; drawTornado(m.result); $('sens-status').textContent = `Done: ${m.result.rows.length * 2 * m.result.reps + m.result.reps + m.result.boot.length} runs.`; $('sens-run').disabled = false; w.terminate(); }
      else { $('sens-status').textContent = 'Failed: ' + m.message; $('sens-run').disabled = false; w.terminate(); }
    };
    w.onerror = err => { $('sens-status').textContent = 'Worker error: ' + err.message; $('sens-run').disabled = false; };
    w.postMessage({ anchors: st.anchors, respondents: D.records, buildings: st.buildings, households: +$('n-hh').value, seed: +$('seed').value || 42,
      centres: e.centres.map(c => ({ id: c.id, lon: c.lon, lat: c.lat })), depot: Object.assign({}, e.depot), levers: Object.assign({}, e.L),
      days: 30, reps: 3, bootstrap: 20 });
  }
  function drawTornado(res) {
    const metric = $('sens-metric').value, M = SA.METRICS[metric], host = $('sens-chart'); clear(host);
    const base = res.base[metric];
    const bs = res.boot.map(b => b[metric]).sort((a, b) => a - b);
    const q = p => bs[Math.min(bs.length - 1, Math.max(0, Math.round(p * (bs.length - 1))))];
    const rows = res.rows.map(r => ({ label: r.label, sub: `${r.low} → ${r.high}`, lo: r.lowRes[metric], hi: r.highRes[metric] }))
      .sort((a, b) => Math.abs(b.hi - b.lo) - Math.abs(a.hi - a.lo));
    const boot = { label: `Survey sampling (bootstrap of ${D.meta.n} responses)`, sub: 'P5–P95', lo: q(0.05), hi: q(0.95) };
    const all = [boot].concat(rows);
    const vals = all.flatMap(r => [r.lo, r.hi]).concat([base]);
    let mn = Math.min(...vals), mx = Math.max(...vals); if (mx - mn < 1e-9) { mx += 1; mn -= 1; }
    const pad = (mx - mn) * 0.08; mn -= pad; mx += pad;
    const W = Math.max(560, host.clientWidth || 760), labelW = 270, rowH = 30, top = 22, H = top + all.length * rowH + 26;
    const S = Charts.svgEl;
    const svg = S('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': 'Tornado chart: sensitivity of ' + M.label }, host);
    const x = v => labelW + (v - mn) / (mx - mn) * (W - labelW - 70);
    for (let i = 0; i <= 4; i++) {
      const v = mn + (mx - mn) * i / 4;
      S('line', { x1: x(v), x2: x(v), y1: top - 4, y2: H - 20, class: 'grid' }, svg);
      S('text', { x: x(v), y: H - 6, class: 'tick', 'text-anchor': 'middle', text: M.fmt(v) }, svg);
    }
    S('line', { x1: x(base), x2: x(base), y1: top - 10, y2: H - 20, class: 'axis', style: { stroke: '#efefef', strokeWidth: 1.5 } }, svg);
    S('text', { x: x(base), y: top - 12, class: 'tick', 'text-anchor': 'middle', text: 'default ' + M.fmt(base) }, svg);
    all.forEach((r, i) => {
      const y = top + i * rowH + 7, g = S('g', { class: 'mark', tabindex: 0 }, svg);
      S('text', { x: labelW - 10, y: y + 11, class: 'label', 'text-anchor': 'end', text: r.label, style: { fill: '#efefef' } }, g);
      if (i === 0) {
        S('rect', { x: x(Math.min(r.lo, r.hi)), y, width: Math.max(2, Math.abs(x(r.hi) - x(r.lo))), height: 14, rx: 3, style: { fill: '#9c9c9c' } }, g);
      } else {
        S('rect', { x: Math.min(x(base), x(r.lo)), y, width: Math.max(1, Math.abs(x(r.lo) - x(base))), height: 14, rx: 3, style: { fill: COL.door } }, g);
        S('rect', { x: Math.min(x(base), x(r.hi)), y, width: Math.max(1, Math.abs(x(r.hi) - x(base))), height: 14, rx: 3, style: { fill: COL.pending } }, g);
      }
      S('text', { x: Math.max(x(r.lo), x(r.hi), x(base)) + 6, y: y + 11, class: 'tick', text: `±${M.fmt(Math.abs(r.hi - r.lo) / 2)}` }, g);
      S('rect', { x: 0, y: y - 7, width: W, height: rowH, class: 'hit' }, g);
      const tip = () => [{ value: M.fmt(r.lo), label: i === 0 ? 'P5' : `low setting (${r.sub.split(' → ')[0]})`, color: i === 0 ? '#9c9c9c' : COL.door },
        { value: M.fmt(r.hi), label: i === 0 ? 'P95' : `high setting (${r.sub.split(' → ')[1]})`, color: i === 0 ? '#9c9c9c' : COL.pending }];
      g.addEventListener('pointermove', ev => Charts.tooltip(ev, tip(), r.label));
      g.addEventListener('pointerleave', Charts.hideTip);
      g.addEventListener('focus', () => Charts.focusTip(g, tip(), r.label));
      g.addEventListener('blur', Charts.hideTip);
    });
    clear($('sens-legend'));
    Charts.legend($('sens-legend'), [{ label: 'Assumption at low value', color: COL.door }, { label: 'Assumption at high value', color: COL.pending }, { label: 'Survey sampling uncertainty (P5–P95)', color: '#9c9c9c' }]);
    const tb = $('sens-table'); clear(tb);
    Charts.table(tb, ['Assumption', 'Low → high', 'Result at low', 'Result at high', 'Swing'],
      all.map(r => [r.label, r.sub, M.fmt(r.lo), M.fmt(r.hi), M.fmt(Math.abs(r.hi - r.lo))]));
    el('p', { class: 'hint' }, tb, `Default result ${M.fmt(base)}. ${res.reps} replications per setting, ${res.days}-day horizon, ${res.households} households. Low/high values are placeholder ranges.`);
  }

  // ------------------------------------------------------------------ household profile
  function showProfile(e, id, view) {
    const h = e && e.hh[id];
    if (!h) return;
    const STATE = { idle: 'Has devices, not yet decided', none: 'No stored devices', queued: 'Waiting for doorstep pickup', assigned: 'Van on the way',
      travelling: 'Travelling to drop-off centre', 'collected-door': 'Collected by doorstep pickup', 'collected-drop': 'Dropped off at a centre',
      blocked: 'Unmet: wants to recycle, no reachable channel', cancelled: 'Unmet: request cancelled' };
    const box = el('div', { class: 'prof' });
    const dl = () => el('dl', {}, box);
    const byType = {}; h.devices.forEach(d => { byType[d] = (byType[d] || 0) + 1; });
    const devText = h.devices.length ? Object.entries(byType).map(([t, n]) => `${n}× ${t}`).join(', ') : 'none';
    if (h.real) {
      el('h4', {}, box, `★ Real booking ${h.bookingId}`);
      const d = dl(); const row = (k, v) => { el('dt', {}, d, k); el('dd', {}, d, v); };
      row('Status', STATE[h.state] || h.state); row('Devices', devText);
      if (h.waitMin != null) row('Waited', (h.waitMin / 60).toFixed(1) + ' h (simulated clock)');
      el('p', { class: 'note' }, box, 'Booked through the booking page; served by the simulated fleet unless a driver confirms it first.');
    } else {
      el('h4', {}, box, `Household #${h.id}`);
      const d = dl(); const row = (k, v) => { el('dt', {}, d, k); el('dd', {}, d, v); };
      row('Status', STATE[h.state] || h.state);
      row('Stored devices', devText);
      if (h.devices.length) row('Weight (illustrative)', h.kg.toFixed(1) + ' kg');
      row('Willingness', h.rec.willingness || '—');
      row('Main barrier', h.rec.barrier || '—');
      row('Motivators', (h.rec.motivators || []).join(', ') || '—');
      row('Preferred channel', h.rec.channel || '—');
      row('Will travel', `${h.rec.distance || '—'} (model: ≤ ${h.maxKm} km)`);
      row('Nearest centre', isFinite(h.nearestKm) ? `C${h.centreId}, ${h.nearestKm.toFixed(1)} km by road (est.)` : 'none');
      if (h.p != null) row('P(recycle in 30 days)', Math.round(h.p * 100) + '% under this scenario');
      if (h.waitMin != null) row('Waited', (h.waitMin / 60).toFixed(1) + ' h');
      el('p', { class: 'note' }, box, `Behaviour copied from survey respondent #${h.respondentId}. ` +
        (h.placement === 'building' ? 'Placed on a real building footprint (Microsoft, ODbL) near PIN ' : 'Location synthetic, near PIN ') + h.anchorPin + '.');
    }
    (view || st.views[0]).popup(h.lon, h.lat, box);
  }

  // ------------------------------------------------------------------ legend & provenance
  function renderLegend() {
    const lg = $('legend'); clear(lg);
    const item = (cls, color, text) => { const r = el('div', { class: 'li' }, lg); el('span', { class: 'sw ' + cls, style: { background: color } }, r); el('span', {}, r, text); };
    item('', COL.door, 'Collected by doorstep pickup');
    item('', COL.drop, 'Dropped off at a centre');
    item('', COL.pending, 'Pending (queued / van en route / travelling)');
    item('ring', 'transparent', 'Unmet demand (no channel / cancelled)');
    item('', st.viewKind === '3d' ? '#a8a8a8' : COL.idle, 'Has devices, not yet decided');
    item('star', '', 'Real booking (from booking page)');
    item('sq', '', 'Drop-off centre (devices received)');
    item('van', '', 'Pickup van (simulated) · trail = last ~75 min');
    item('gps', '', 'Van reporting live GPS');
    item('line', COL.door, 'Active van route');
    if (st.buildings) item('bld', '#3a414c', 'Building footprint (heights illustrative)');
  }
  function renderProvenance() {
    const p = $('provenance'); clear(p);
    const para = parts => { const d = el('div', {}, p); parts.forEach(([b, t]) => { if (b) el('b', {}, d, t); else d.appendChild(document.createTextNode(t)); }); d.style.margin = '4px 0'; return d; };
    para([[0, 'Behaviour: '], [1, `${D.meta.n} survey respondents`], [0, ` (resampled; target ${D.meta.target_n}).`]]);
    para([[0, 'Service area: '], [1, `${st.anchors.length} PIN-code anchor(s)`], [0, ` via ${st.provider || '—'}.`]]);
    if (st.buildingsMeta) {
      const onB = st.gen ? st.gen.households.filter(h => h.placement === 'building').length : 0;
      para([[0, 'Locations: '], [1, `${st.buildingsMeta.count.toLocaleString()} building footprints`], [0, ` — ${st.buildingsMeta.source} (${st.buildingsMeta.licence}). ${st.gen ? Math.round(onB / st.gen.households.length * 100) : 0}% of households placed on a real building; which household sits on which building is synthetic.`]]);
    } else para([[0, 'Locations: '], [1, 'synthetic scatter'], [0, ' — run twin/pipeline/fetch_buildings.py for real building footprints.']]);
    if (st.anchors.length) {
      const t = el('table', {}, p); const hr = el('tr', {}, t);
      ['PIN', 'Responses', 'Located as'].forEach(h => el('th', {}, hr, h));
      st.anchors.forEach(a => { const r = el('tr', {}, t); el('td', {}, r, a.pin); el('td', {}, r, String(a.weight)); el('td', {}, r, (a.label || '').split(',').slice(0, 2).join(',')); });
    }
    if (st.excluded.length) {
      const d = el('details', {}, p); el('summary', {}, d, `${st.excluded.length} PIN code(s) not used`);
      st.excluded.forEach(x => el('div', {}, d, `${x.pin}: ${x.reason}`));
    }
    para([[0, 'Basemap: '], [1, st.views[0] ? st.views[0].basemapName : '—']]);
    para([[0, 'Routing: '], [1, Svc.routerName(settings)], [0, ` — ${st.routeStatus}`]]).id = 'prov-route';
    const d = el('details', {}, p); el('summary', {}, d, 'Synthetic parameters (placeholders)');
    const t = el('table', {}, d), S = T.SYNTHETIC;
    [['Households', $('n-hh').value], ['Spread around PIN (km, σ)', S.householdSpreadKm], ['Decision hours', `${fmtClock(S.activeStartMin)}–${fmtClock(S.activeEndMin)}`],
      ['Van shift', `${fmtClock(S.shiftStartMin)}–${fmtClock(S.shiftEndMin)}`], ['Centre hours', `${fmtClock(S.centreOpenMin)}–${fmtClock(S.centreCloseMin)}`],
      ['Van speed (km/h)', S.vanSpeedKmh], ['Resident speed (km/h)', S.consumerSpeedKmh], ['Minutes per pickup', S.serviceMinPerStop],
      ['Max stops / trip', S.maxStopsPerTrip], ['Van capacity (devices)', S.vanCapacityDevices], ['Patience (days)', T.BEHAVIOUR.patienceDays],
      ['Building weight (m², clamp)', `${S.buildingWeightMinM2}–${S.buildingWeightMaxM2}`], ['Building heights', 'illustrative 1–4 floors'], ['Device weights', 'illustrative, per type']]
      .forEach(([k, v]) => { const r = el('tr', {}, t); el('td', {}, r, k); el('td', {}, r, String(v)); });
  }

  // ------------------------------------------------------------------ live panels
  function renderKpis() {
    const box = $('kpis'); clear(box);
    const e = st.engines[0], k = e.kpis();
    const tile = (label, value, note, hero) => { const t = el('div', { class: 'kpi' + (hero ? ' hero' : '') }, box); el('div', { class: 'l' }, t, label); el('div', { class: 'v' }, t, value); if (note) el('div', { class: 'n' }, t, note); };
    const pfx = st.engines.length > 1 ? 'A · ' : '';
    tile(pfx + 'Devices collected', int(k.devicesCollected), `${int(k.doorDevices)} doorstep · ${int(k.dropDevices)} drop-off · ${Math.round(k.devicesCollected / Math.max(1, k.devicesStored) * 100)}% of ${int(k.devicesStored)} stored`, true);
    if (st.engines.length > 1) return renderCompare();
    tile('Households participating', Math.round(k.participation * 100) + '%', `of ${int(k.householdsWithDevices)} with devices`);
    tile('Weight recovered', int(k.kgCollected) + ' kg', 'illustrative weights');
    tile('Doorstep queue', int(k.queue), `mean wait ${k.meanWaitH.toFixed(1)} h`);
    tile('Unmet demand', int(k.unmet + k.cancelled), `${int(k.unmet)} no channel · ${int(k.cancelled)} cancelled`);
    tile('Van km', int(k.vanKm), `${k.kmPerDoorDevice.toFixed(2)} km per device · ${k.trips} trips`);
    tile('Van utilisation', Math.round(k.vanUtilisation * 100) + '%', 'share of shift hours busy');
    if (k.realBookings) tile('Real bookings', `${k.realCollected}/${k.realBookings}`, `collected · ${k.realPending} open`);
  }
  function renderCompare() {
    const [a, b] = st.engines.map(e => e.kpis());
    const host = $('cmp-table'); clear(host);
    const rows = [
      ['Devices collected', 'devicesCollected', int, 1], ['Participation', 'participation', v => (v * 100).toFixed(1) + '%', 1],
      ['Doorstep queue', 'queue', int, -1], ['Mean wait (h)', 'meanWaitH', v => v.toFixed(1), -1],
      ['Unmet demand', null, int, -1], ['Van km', 'vanKm', int, 0], ['Van utilisation', 'vanUtilisation', v => Math.round(v * 100) + '%', 0],
    ];
    const t = el('table', { class: 'cmp' }, host), hr = el('tr', {}, el('thead', {}, t));
    ['Metric', 'A', 'B', 'B − A'].forEach(h => el('th', {}, hr, h));
    const tb = el('tbody', {}, t);
    for (const [label, key, f, good] of rows) {
      const va = key ? a[key] : a.unmet + a.cancelled, vb = key ? b[key] : b.unmet + b.cancelled, d = vb - va;
      const r = el('tr', {}, tb);
      el('td', {}, r, label); el('td', {}, r, f(va)); el('td', {}, r, f(vb));
      const dc = el('td', {}, r, (d > 0 ? '+' : d < 0 ? '−' : '±') + f(Math.abs(d)).replace(/^-/, ''));
      if (good && Math.abs(d) > 1e-9) { const better = good * d > 0; dc.className = better ? 'better' : 'worse'; dc.textContent += better ? ' ▲' : ' ▼'; }
    }
    el('p', { class: 'hint' }, host, `A: ${st.engines[0].describeLevers()} · ${st.engines[0].centres.length} centres. B: ${st.engines[1].describeLevers()} · ${st.engines[1].centres.length} centres. ▲ better / ▼ worse for B.`);
  }
  function renderCharts() {
    const cmp = st.engines.length > 1;
    $('cmp-card').hidden = !cmp;
    const e = st.engines[0], s = e.series;
    if (s.t.length < 2) return;
    const lgD = $('lg-devices'), lgQ = $('lg-queue'); clear(lgD); clear(lgQ);
    if (cmp) {
      const sB = st.engines[1].series, n = Math.min(s.t.length, sB.t.length);
      $('ch1-title').firstChild.textContent = 'Devices collected, A vs B ';
      Charts.line($('ch-devices'), [
        { name: 'Scenario A', values: s.doorDevices.slice(0, n).map((v, i) => v + s.dropDevices[i]), color: SCEN_COLORS[0] },
        { name: 'Scenario B', values: sB.doorDevices.slice(0, n).map((v, i) => v + sB.dropDevices[i]), color: SCEN_COLORS[1] },
      ], { height: 150, xLabel: 'Hour', format: v => int(v) + ' devices', ariaLabel: 'Cumulative devices, scenario A vs B' });
      Charts.line($('ch-queue'), [{ name: 'Scenario A', values: s.queue.slice(0, n), color: SCEN_COLORS[0] }, { name: 'Scenario B', values: sB.queue.slice(0, n), color: SCEN_COLORS[1] }],
        { height: 120, xLabel: 'Hour', format: v => int(v) + ' requests', ariaLabel: 'Doorstep queue, A vs B' });
      const items = [{ label: 'Scenario A', color: SCEN_COLORS[0], shape: 'line' }, { label: 'Scenario B', color: SCEN_COLORS[1], shape: 'line' }];
      Charts.legend(lgD, items); Charts.legend(lgQ, items);
    } else {
      $('ch1-title').firstChild.textContent = 'Devices collected ';
      Charts.line($('ch-devices'), [{ name: 'Doorstep pickup', values: s.doorDevices, color: COL.door }, { name: 'Drop-off centres', values: s.dropDevices, color: COL.drop }],
        { height: 150, xLabel: 'Hour', format: v => int(v) + ' devices', ariaLabel: 'Cumulative devices collected by channel' });
      Charts.legend(lgD, [{ label: 'Doorstep pickup', color: COL.door, shape: 'line' }, { label: 'Drop-off centres', color: COL.drop, shape: 'line' }]);
      Charts.line($('ch-queue'), [{ name: 'Requests waiting', values: s.queue, color: COL.pending }],
        { height: 120, xLabel: 'Hour', format: v => int(v) + ' requests', ariaLabel: 'Doorstep queue length' });
    }
  }
  const KIND_COLOR = { pickup: COL.door, dropoff: COL.drop, request: COL.pending, unmet: '#efefef', cancel: '#efefef', dispatch: COL.door, lever: '#9c9c9c', network: '#9c9c9c', info: '#9c9c9c', return: '#5e5e5e', real: '#ffd166' };
  function consumeEvents(nowReal) {
    st.engines.forEach((e, ei) => {
      const fresh = e.log.filter(x => x.seq > (st.lastSeq[ei] || 0));
      if (!fresh.length) return;
      st.lastSeq[ei] = fresh[fresh.length - 1].seq;
      for (const ev of fresh) {
        if (ev.id != null && ['pickup', 'dropoff', 'request', 'unmet', 'cancel', 'real'].includes(ev.kind)) {
          const h = e.hh[ev.id];
          st.pulses.push({ view: ei, lon: h.lon, lat: h.lat, color: KIND_COLOR[ev.kind], born: nowReal });
        }
      }
      if (ei !== 0) return;   // feed shows scenario A (or the single scenario)
      const feed = $('feed');
      for (const ev of fresh.slice(-25)) {
        if (ev.kind === 'request' && Math.random() < 0.6) continue;
        const li = el('li', { class: (ev.id != null ? 'go ' : '') + (ev.kind === 'real' || /REAL/.test(ev.text) ? 'real' : '') });
        el('span', { class: 'k', style: { background: KIND_COLOR[ev.kind] || '#9c9c9c' } }, li);
        el('time', {}, li, `D${Math.floor(ev.t / 1440) + 1} ${fmtClock(ev.t)}`);
        el('span', {}, li, ev.text);
        if (ev.id != null) li.onclick = () => { const h = e.hh[ev.id]; st.views[0].flyTo(h.lon, h.lat); showProfile(e, ev.id, st.views[0]); };
        feed.insertBefore(li, feed.firstChild);
      }
      while (feed.children.length > 120) feed.removeChild(feed.lastChild);
    });
    if (st.pulses.length > 120) st.pulses.splice(0, st.pulses.length - 120);
  }

  // ------------------------------------------------------------------ main loop
  let lastTs = performance.now();
  function frame(ts) {
    const dt = Math.min(0.25, (ts - lastTs) / 1000); lastTs = ts;
    const E = st.engines;
    if (E.length && st.views.length) {
      const blocked = E.some(e => e.blocked);
      if (st.playing && !blocked) {
        const target = st.timeMode === 'live' ? st.liveBase + (ts - st.liveStartReal) / 60000 : E[0].now + dt * st.speed;
        E.forEach(e => e.advance(target));
      }
      $('busy').hidden = !blocked;
      const now = E[0].now, m = now % 1440;
      $('clock-day').textContent = 'Day ' + (Math.floor(now / 1440) + 1); $('clock-time').textContent = fmtClock(now);
      $('clock-phase').textContent = (st.timeMode === 'live' ? 'live · ' : '') + ((m >= 6 * 60 && m < 18.5 * 60) ? 'daylight' : 'night');
      consumeEvents(ts);
      st.pulses = st.pulses.filter(p => ts - p.born < 1400);
      st.views.forEach((v, i) => {
        const e = E[i] || E[0];
        if (e.version !== st.lastVersion[i] && ts - st.lastStateDraw > 250) { v.refreshStates(); st.lastVersion[i] = e.version; }
        v.update(e, st.pulses.filter(p => p.view === (E[i] ? i : 0)).map(p => ({ lon: p.lon, lat: p.lat, color: p.color, age: (ts - p.born) / 1400 })), now);
      });
      if (ts - st.lastStateDraw > 250) st.lastStateDraw = ts;
      if (ts - st.lastPanel > 1000) {
        st.lastPanel = ts; renderKpis(); renderCharts(); drawNetwork(); if (st.live.ok) renderLivePanel();
        const pr = document.getElementById('prov-route'); if (pr) pr.lastChild.textContent = ` — ${st.routeStatus}`;
      }
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  boot();
  window.__twin = st; // for debugging in the browser console
})();
