(function () {
  'use strict';
  const { TYPES, ICONS, SLOT_LABEL, WIPE_METHODS, STATUS_LABEL, STYLE, $, el, clear, api, total, fmtTime, fmtDate, ago, toast, deviceSummary, centre, stream } = window.ET;
  const KEY = 'ecotrace-bookings';
  const counts = Object.fromEntries(TYPES.map(t => [t, 0]));
  let point = null, marker = null, slot = 'any', map = null, centreP = centre();

  // ---------------------------------------------------------------- saved bookings (this device only)
  const saved = () => { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) { return []; } };
  function save(id, token) {
    const list = saved().filter(b => b.id !== id);
    list.unshift({ id, token, at: Date.now() });
    try { localStorage.setItem(KEY, JSON.stringify(list.slice(0, 30))); } catch (e) { /* private mode */ }
  }
  try {   // migrate the single booking stored by the previous version
    const old = JSON.parse(localStorage.getItem('ecotrace-booking') || 'null');
    if (old && old.id) { save(old.id, old.token); localStorage.removeItem('ecotrace-booking'); }
  } catch (e) { /* ignore */ }
  $('nav-mine').hidden = !saved().length;

  // ---------------------------------------------------------------- views
  function show(v) { for (const id of ['v-form', 'v-track', 'v-mine']) $(id).hidden = id !== v; window.scrollTo(0, 0); }
  function route() {
    const h = new URLSearchParams(location.hash.slice(1));
    if (h.get('b') && h.get('t')) { save(h.get('b'), h.get('t')); return track(h.get('b'), h.get('t')); }
    if (location.hash === '#mine') return mine();
    stopTracking(); show('v-form'); initForm();
  }
  window.addEventListener('hashchange', route);

  // ---------------------------------------------------------------- wizard
  let formReady = false;
  function initForm() {
    if (formReady) return; formReady = true;
    for (const t of TYPES) {
      const card = el('div', { class: 'dev' }, $('devices'));
      el('span', { class: 'ico', 'aria-hidden': 'true' }, card, ICONS[t]);
      el('span', { class: 'name' }, card, t);
      const st = el('div', { class: 'stepper' }, card);
      const minus = el('button', { type: 'button', 'aria-label': 'Fewer ' + t }, st, '−');
      const out = el('output', { 'aria-live': 'polite' }, st, '0');
      const plus = el('button', { type: 'button', 'aria-label': 'More ' + t }, st, '+');
      const set = n => { counts[t] = Math.max(0, Math.min(50, n)); out.textContent = counts[t]; card.classList.toggle('on', counts[t] > 0); devChanged(); };
      minus.onclick = () => set(counts[t] - 1); plus.onclick = () => set(counts[t] + 1);
    }
    for (const [v, label] of Object.entries(SLOT_LABEL)) {
      const [a, b] = label.split(/ (?=\d)/);
      const s = el('div', { class: 'slot', role: 'radio', tabindex: '0', 'aria-checked': v === slot ? 'true' : 'false', 'data-v': v }, $('slots'));
      el('span', {}, s, a); if (b) el('small', {}, s, b);
      const pick = () => { slot = v; for (const c of $('slots').children) c.setAttribute('aria-checked', c.dataset.v === v ? 'true' : 'false'); summary(); };
      s.onclick = pick; s.onkeydown = e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); pick(); } };
    }
    $('dd').onchange = summary;
    $('next1').onclick = () => step(2); $('back2').onclick = () => step(1);
    $('next2').onclick = () => step(3); $('back3').onclick = () => step(2);
    $('submit').onclick = submit;
    map = new maplibregl.Map({ container: 'map', style: STYLE, center: [74.87, 32.72], zoom: 12, attributionControl: { compact: true } });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    centreP.then(c => c && map.jumpTo({ center: [c.lon, c.lat], zoom: 12.5 }));
    map.on('click', e => setPoint(e.lngLat.lng, e.lngLat.lat, 'Pin dropped'));
    $('locate').onclick = () => {
      if (!navigator.geolocation || !window.isSecureContext) { $('loc-status').textContent = 'Location needs https — tap the map instead.'; return; }
      $('loc-status').textContent = 'Finding you…';
      navigator.geolocation.getCurrentPosition(p => { setPoint(p.coords.longitude, p.coords.latitude, `Located (±${Math.round(p.coords.accuracy)} m) — drag the map pin if needed`); map.flyTo({ center: [p.coords.longitude, p.coords.latitude], zoom: 16 }); },
        e => { $('loc-status').textContent = 'Could not get your location: ' + e.message + '. Tap the map instead.'; }, { enableHighAccuracy: true, timeout: 12000 });
    };
  }
  function setPoint(lon, lat, msg) {
    point = { lon, lat };
    if (!marker) {
      marker = new maplibregl.Marker({ color: '#F2603C', draggable: true }).setLngLat([lon, lat]).addTo(map);
      marker.on('dragend', () => { const p = marker.getLngLat(); point = { lon: p.lng, lat: p.lat }; });
    } else marker.setLngLat([lon, lat]);
    $('loc-status').textContent = msg + ' ✓'; $('next1').disabled = false;
  }
  function devChanged() {
    const n = total(counts);
    $('dev-total').textContent = n ? `${n} item${n > 1 ? 's' : ''} selected.` : 'Nothing selected yet.';
    $('next2').disabled = !n; summary();
  }
  function summary() {
    const chosen = Object.fromEntries(Object.entries(counts).filter(([, v]) => v));
    $('summary').textContent = `${deviceSummary(chosen) || 'No items'} · ${SLOT_LABEL[slot]} · data wipe: ${$('dd').checked ? 'yes' : 'no'}`;
  }
  function step(n) {
    ['step1', 'step2', 'step3'].forEach((id, i) => { $(id).hidden = i + 1 !== n; $('p' + (i + 1)).classList.toggle('on', i < n); });
    if (n === 1 && map) setTimeout(() => map.resize(), 0);
    $('step' + n).scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  async function submit() {
    $('err').textContent = ''; $('submit').disabled = true; $('submit').textContent = 'Booking…';
    try {
      const devices = Object.fromEntries(Object.entries(counts).filter(([, v]) => v));
      const b = await api('POST', '/api/bookings', { lat: point.lat, lon: point.lon, devices, dataDeletion: $('dd').checked, slot, note: $('note').value.trim() });
      save(b.id, b.token);
      location.hash = `b=${b.id}&t=${b.token}`;
    } catch (e) {
      $('err').textContent = e.message;
    } finally { $('submit').disabled = false; $('submit').textContent = 'Confirm free pickup ✓'; }
  }

  // ---------------------------------------------------------------- tracking
  let live = null, tmap = null, vanMk = null, homeMk = null, current = null;
  function stopTracking() { if (live) { live.close(); live = null; } }
  async function track(id, token) {
    stopTracking(); show('v-track'); $('nav-mine').hidden = false;
    $('t-title').textContent = 'Loading booking…';
    const q = `?t=${encodeURIComponent(token)}`;
    let b;
    try { b = await api('GET', `/api/public/bookings/${encodeURIComponent(id)}${q}`); }
    catch (e) { $('t-title').textContent = 'Booking not found'; $('t-status').textContent = 'The link may be incomplete, or the booking was removed.'; return; }
    current = { id, token };
    render(b, b.vanLive);
    $('t-copy').onclick = async () => {
      const url = `${location.origin}/book#b=${id}&t=${token}`;
      try { await navigator.clipboard.writeText(url); toast('Private link copied'); } catch (e) { prompt('Copy this private link:', url); }
    };
    $('t-cancel').onclick = () => $('cancel-dlg').showModal();
    $('cancel-no').onclick = () => $('cancel-dlg').close();
    $('cancel-yes').onclick = async () => {
      $('cancel-dlg').close();
      try { render(await api('POST', `/api/public/bookings/${id}/cancel${q}`, {}), null); toast('Booking cancelled'); } catch (e) { toast(e.message); }
    };
    live = stream(`/api/public/stream?b=${encodeURIComponent(id)}&t=${encodeURIComponent(token)}`, {
      booking: nb => { const keepVan = nb.status === 'assigned' ? undefined : null; render(nb, keepVan); },
      van: v => showVan(v),
      onstate: ok => { $('t-live').textContent = ok ? '● Live — this page updates by itself.' : '○ Reconnecting…'; }
    });
  }
  function render(b, vanLive) {
    const order = ['pending', 'assigned', 'collected', 'handed_over'], idx = order.indexOf(b.status);
    Array.from($('timeline').children).forEach((li, i) => { li.classList.toggle('done', idx >= 0 && i <= idx); li.classList.toggle('now', i === idx); });
    $('t-pill').textContent = 'Booking ' + b.id;
    $('t-title').textContent = { pending: 'Booked — we’ll assign a van soon.', assigned: 'A van is on the way!', collected: 'Collected — thank you! 🎉',
      handed_over: 'Handed to the recycler ♻️', cancelled: 'This booking was cancelled.' }[b.status] || STATUS_LABEL[b.status];
    $('t-status').textContent = b.status === 'assigned' ? `Van ${b.van} is assigned to your pickup.` : b.status === 'pending' ? `Booked ${ago(b.createdAt)} · ${SLOT_LABEL[b.slot]}.`
      : b.status === 'cancelled' ? 'Nothing else to do here.' : `Collected ${fmtTime(b.collectedAt)}${b.weightKg != null ? ` · ${b.weightKg} kg` : ''}.`;
    $('t-items').textContent = deviceSummary(b.devices);
    $('t-wipe').textContent = !b.dataDeletion ? 'Data wipe: not requested.' : b.wipeStatus === 'done'
      ? `Data wipe: done ${fmtDate(b.wipeAt)} — ${WIPE_METHODS[b.wipeMethod] || b.wipeMethod}.` : 'Data wipe: requested — we’ll record it after collection.';
    $('t-cancel').hidden = !(b.status === 'pending' || b.status === 'assigned');
    const cert = $('t-cert');
    cert.hidden = !b.certNo;
    if (b.certNo) cert.href = `/api/public/bookings/${b.id}/certificate.pdf?t=${encodeURIComponent(current.token)}`;
    if (vanLive === null || b.status !== 'assigned') hideVan(); else if (vanLive) showVan(vanLive);
  }
  function hideVan() { $('t-eta').hidden = true; $('tmap').hidden = true; }
  function showVan(v) {
    $('t-eta').hidden = false; clear($('t-eta'));
    el('span', { class: 'eta' }, $('t-eta'), `🛺 about ${v.etaMin} min away · ~${v.km} km`);
    el('span', { class: 'tiny muted', style: 'margin-left:8px' }, $('t-eta'), `approx. · van GPS ${ago(v.updatedAt)}`);
    $('tmap').hidden = false;
    if (!tmap) {
      tmap = new maplibregl.Map({ container: 'tmap', style: STYLE, center: [v.lon, v.lat], zoom: 13, attributionControl: { compact: true }, interactive: true });
      const e = document.createElement('div'); e.className = 'van-pin'; e.textContent = '🛺';
      vanMk = new maplibregl.Marker({ element: e }).setLngLat([v.lon, v.lat]).addTo(tmap);
    } else { vanMk.setLngLat([v.lon, v.lat]); tmap.easeTo({ center: [v.lon, v.lat] }); }
    setTimeout(() => tmap.resize(), 0);
  }

  // ---------------------------------------------------------------- my bookings
  async function mine() {
    stopTracking(); show('v-mine');
    const box = clear($('mine-list')), list = saved();
    if (!list.length) { el('p', { class: 'empty card flat' }, box, 'No bookings saved on this device yet.'); return; }
    for (const s of list) {
      const a = el('a', { class: 'card', href: `#b=${s.id}&t=${s.token}`, style: 'text-decoration:none;display:flex;justify-content:space-between;gap:10px;align-items:center;padding:14px 16px' }, box);
      const left = el('div', {}, a); el('b', {}, left, s.id); const sub = el('div', { class: 'small muted' }, left, 'Loading…');
      const badge = el('span', { class: 'status' }, a, '…');
      api('GET', `/api/public/bookings/${s.id}?t=${encodeURIComponent(s.token)}`).then(b => {
        sub.textContent = `${total(b.devices)} item(s) · booked ${fmtDate(b.createdAt)}`; badge.textContent = STATUS_LABEL[b.status]; badge.className = 'status ' + b.status;
      }).catch(() => { sub.textContent = 'No longer available'; badge.textContent = '—'; });
    }
  }

  route();
})();
