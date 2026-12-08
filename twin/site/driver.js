(function () {
  'use strict';
  const { TYPES, ICONS, WIPE_METHODS, SLOT_LABEL, STYLE, $, el, clear, api, total, ago, toast, deviceSummary, centre, stream } = window.ET;
  const S = { staff: true };
  const bookings = new Map(), markers = new Map();
  let tab = 'mine', me = null, meMk = null, watch = null, lastSent = 0, wakeLock = null;

  for (let i = 1; i <= 12; i++) el('option', { value: i }, $('van'), 'Van ' + i);
  $('van').value = localStorage.getItem('ecotrace-van') || '1';
  $('van').onchange = () => { localStorage.setItem('ecotrace-van', $('van').value); render(); };
  const van = () => +$('van').value;
  for (const [k, v] of Object.entries(WIPE_METHODS)) { el('option', { value: k }, $('cl-wipe'), v); el('option', { value: k }, $('wp-method'), v); }

  api('GET', '/api/me', undefined, S).then(m => { $('who').textContent = m.user ? `${m.user} · ${m.role}` : ''; });

  // ---------------------------------------------------------------- map + GPS
  const map = new maplibregl.Map({ container: 'map', style: STYLE, center: [74.87, 32.72], zoom: 12, attributionControl: { compact: true } });
  centre().then(c => c && map.jumpTo({ center: [c.lon, c.lat], zoom: 12 }));
  const dist = (a, b) => Math.hypot((a.lon - b.lon) * 111.32 * Math.cos(a.lat * Math.PI / 180), (a.lat - b.lat) * 110.574);
  async function sendPos(lon, lat, heading, speed) {
    me = { lon, lat };
    if (!meMk) { const e = document.createElement('div'); e.className = 'me-pin'; meMk = new maplibregl.Marker({ element: e }).setLngLat([lon, lat]).addTo(map); }
    else meMk.setLngLat([lon, lat]);
    if (Date.now() - lastSent < 5000) return;
    lastSent = Date.now();
    try { await api('POST', `/api/vans/${van()}/position`, { lat, lon, heading: heading || 0, speed: speed || 0 }, S); $('gps-status').textContent = `Sharing as van ${van()} · last sent ${new Date().toLocaleTimeString()}`; }
    catch (e) { $('gps-status').textContent = 'Could not send position: ' + e.message; }
    render();
  }
  map.on('click', e => { if (watch == null) { lastSent = 0; sendPos(e.lngLat.lng, e.lngLat.lat); } });
  $('gps').onclick = async () => {
    if (watch != null) {
      navigator.geolocation.clearWatch(watch); watch = null; $('gps').textContent = '📡 Start sharing GPS'; $('gps-status').textContent = 'Stopped sharing.';
      if (wakeLock) { wakeLock.release().catch(() => {}); wakeLock = null; }
      return;
    }
    if (!navigator.geolocation || !window.isSecureContext) { $('gps-status').textContent = 'GPS needs https. For testing, tap the map to set a position.'; return; }
    watch = navigator.geolocation.watchPosition(p => sendPos(p.coords.longitude, p.coords.latitude, p.coords.heading, p.coords.speed),
      e => { $('gps-status').textContent = 'GPS error: ' + e.message; }, { enableHighAccuracy: true, maximumAge: 5000 });
    $('gps').textContent = '■ Stop sharing';
    try { if ('wakeLock' in navigator) wakeLock = await navigator.wakeLock.request('screen'); } catch (e) { /* optional: keeps the screen on while driving */ }
  };

  // ---------------------------------------------------------------- lists
  document.querySelectorAll('[role=tab]').forEach(b => b.onclick = () => {
    tab = b.dataset.t; document.querySelectorAll('[role=tab]').forEach(x => x.setAttribute('aria-selected', x === b ? 'true' : 'false')); render();
  });
  const patch = (b, body) => api('PATCH', '/api/bookings/' + b.id, body, S).then(nb => { bookings.set(nb.id, nb); render(); return nb; }).catch(e => toast(e.message));
  const startOfDay = () => { const d = new Date(); d.setHours(0, 0, 0, 0); return d.getTime() / 1000; };
  function groups() {
    const all = [...bookings.values()];
    return {
      mine: all.filter(b => b.status === 'assigned' && b.van === van()),
      open: all.filter(b => b.status === 'pending' || (b.status === 'assigned' && b.van !== van())),
      wipe: all.filter(b => (b.status === 'collected' || b.status === 'handed_over') && b.dataDeletion && b.wipeStatus !== 'done'),
      done: all.filter(b => (b.status === 'collected' || b.status === 'handed_over') && b.collectedAt >= startOfDay()),
    };
  }
  function item(b, actions) {
    const li = el('li', { class: 'stop' });
    const top = el('div', { class: 'top' }, li);
    el('b', {}, top, `${b.id} · ${total(b.devices)} item${total(b.devices) > 1 ? 's' : ''}`);
    el('span', { class: 'small muted' }, top, me ? dist(me, b).toFixed(1) + ' km' : (b.area || ''));
    el('div', { class: 'meta' }, li, [deviceSummary(b.devices), SLOT_LABEL[b.slot], b.dataDeletion ? '🧽 wipe requested' : '', b.note ? '“' + b.note + '”' : '',
      b.status === 'assigned' && b.van !== van() ? `with van ${b.van}` : '', b.collectedAt ? 'collected ' + ago(b.collectedAt) : ''].filter(Boolean).join(' · '));
    const row = el('div', { class: 'row' }, li);
    for (const [label, fn, cls] of actions) el('button', { type: 'button', class: 'btn small ' + (cls || ''), on: { click: fn } }, row, label);
    if (b.status === 'pending' || b.status === 'assigned')
      el('a', { class: 'btn small', target: '_blank', rel: 'noopener', href: `https://www.google.com/maps/dir/?api=1&destination=${b.lat},${b.lon}` }, row, '🧭 Navigate');
    li.addEventListener('click', e => { if (e.target === li || e.target.closest('.top')) map.easeTo({ center: [b.lon, b.lat], zoom: 15 }); });
    return li;
  }
  function render() {
    const g = groups();
    if (me) for (const k of ['mine', 'open']) g[k].sort((a, b) => dist(me, a) - dist(me, b));
    $('c-mine').textContent = g.mine.length; $('c-open').textContent = g.open.length; $('c-wipe').textContent = g.wipe.length;
    const list = clear($('list'));
    const rows = g[tab];
    for (const b of rows) {
      const acts = tab === 'mine' ? [['✓ Collected…', () => collect(b), 'primary'], ['Release', () => patch(b, { status: 'pending', source: 'driver' }).then(() => toast('Released'))]]
        : tab === 'open' ? [['Take it', () => patch(b, { status: 'assigned', van: van(), source: 'driver' }).then(nb => nb && toast(`${b.id} added to your stops`)), 'lime']]
        : tab === 'wipe' ? [['🧽 Record wipe…', () => wipe(b), 'primary']] : [];
      list.appendChild(item(b, acts));
    }
    if (!rows.length) el('li', { class: 'empty panel' }, list, { mine: 'No stops on this van. Take one from “Open”.', open: 'No open bookings right now.',
      wipe: 'No wipes outstanding. 🎉', done: 'Nothing collected today yet.' }[tab]);
    for (const b of bookings.values()) {   // map markers for open work
      const show = b.status === 'pending' || b.status === 'assigned';
      let mk = markers.get(b.id);
      const color = b.status === 'pending' ? '#F2603C' : b.van === van() ? '#1E1B3A' : '#257de0';
      if (mk && (!show || mk._c !== color)) { mk.remove(); markers.delete(b.id); mk = null; }
      if (show && !mk) { mk = new maplibregl.Marker({ color }).setLngLat([b.lon, b.lat]).addTo(map); mk._c = color; markers.set(b.id, mk); }
    }
  }

  // ---------------------------------------------------------------- collect + wipe dialogs
  let cur = null, devs = {};
  function collect(b) {
    cur = b; devs = Object.assign({}, b.devices);
    $('cl-title').textContent = `Collect ${b.id}`; $('cl-sub').textContent = 'Check the counts actually handed over.'; $('cl-err').textContent = '';
    $('cl-kg').value = ''; $('cl-wipe').value = ''; $('cl-wipe-box').hidden = !b.dataDeletion;
    const box = clear($('cl-devices'));
    for (const t of TYPES) {
      if (!(t in devs) && !b.devices[t]) continue;
      const c = el('div', { class: 'dev on' }, box); el('span', { class: 'ico' }, c, ICONS[t]); el('span', { class: 'name' }, c, t);
      const st = el('div', { class: 'stepper' }, c);
      const o = el('output', {}, null, String(devs[t] || 0));
      el('button', { type: 'button', on: { click: () => { devs[t] = Math.max(0, (devs[t] || 0) - 1); o.textContent = devs[t]; } } }, st, '−'); st.appendChild(o);
      el('button', { type: 'button', on: { click: () => { devs[t] = Math.min(50, (devs[t] || 0) + 1); o.textContent = devs[t]; } } }, st, '+');
    }
    $('collect').showModal();
  }
  $('cl-ok').onclick = async e => {
    e.preventDefault();
    const body = { van: van(), devices: devs };
    if ($('cl-kg').value !== '') body.weightKg = +$('cl-kg').value;
    if ($('cl-wipe').value) body.wipeMethod = $('cl-wipe').value;
    if (!total(devs)) { $('cl-err').textContent = 'At least one item must be handed over — otherwise ask dispatch to cancel.'; return; }
    try { const nb = await api('POST', `/api/bookings/${cur.id}/collect`, body, S); bookings.set(nb.id, nb); $('collect').close(); render(); toast(`${nb.id} collected · record ${nb.certNo}`); }
    catch (err) { $('cl-err').textContent = err.message; }
  };
  function wipe(b) { cur = b; $('wp-title').textContent = `Record data wipe · ${b.id}`; $('wp-err').textContent = ''; $('wipe').showModal(); }
  $('wp-ok').onclick = async e => {
    e.preventDefault();
    try { const nb = await api('POST', `/api/bookings/${cur.id}/wipe`, { method: $('wp-method').value }, S); bookings.set(nb.id, nb); $('wipe').close(); render(); toast('Wipe recorded'); }
    catch (err) { $('wp-err').textContent = err.message; }
  };

  // ---------------------------------------------------------------- data
  function load() { return api('GET', '/api/bookings', undefined, S).then(list => { bookings.clear(); list.forEach(b => bookings.set(b.id, b)); render(); }); }
  load().catch(e => toast(e.message));
  stream('/api/stream', {
    booking: b => { bookings.set(b.id, b); render(); },
    reset: () => { bookings.clear(); render(); },
    onstate: ok => { $('conn').textContent = ok ? '● live' : '○ reconnecting'; if (ok) load().catch(() => {}); }
  });
})();
