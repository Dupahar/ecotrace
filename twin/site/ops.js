(function () {
  'use strict';
  const { WIPE_METHODS, SLOT_LABEL, STATUS_LABEL, STYLE, $, el, clear, api, total, fmtNum, fmtTime, ago, toast, centre, stream } = window.ET;
  const S = { staff: true };
  const bookings = new Map();
  let me = { role: 'dispatcher' }, tab = 'overview', statusFilter = 'pending,assigned', omap = null;
  const omarkers = new Map(), vanMarkers = new Map();
  for (const [k, v] of Object.entries(WIPE_METHODS)) el('option', { value: k }, $('dc-wipe'), v);

  // ---------------------------------------------------------------- shell
  document.querySelectorAll('[role=tab]').forEach(b => b.onclick = () => go(b.dataset.t));
  function go(t) {
    tab = t;
    document.querySelectorAll('[role=tab]').forEach(x => x.setAttribute('aria-selected', x.dataset.t === t ? 'true' : 'false'));
    for (const s of ['overview', 'bookings', 'handover', 'audit', 'team']) $('t-' + s).hidden = s !== t;
    history.replaceState(null, '', '#' + t);
    ({ overview: overview, bookings: renderBookings, handover: handover, audit: audit, team: team })[t]();
  }
  $('pw-btn').onclick = () => { $('pw-err').textContent = ''; $('dlg-pw').showModal(); };
  $('pw-ok').onclick = async e => {
    e.preventDefault();
    try { await api('POST', '/api/me/password', { current: $('pw-cur').value, new: $('pw-new').value }, S); location.href = '/login?next=/ops'; }
    catch (err) { $('pw-err').textContent = err.message; }
  };

  // ---------------------------------------------------------------- overview
  async function overview() {
    let a;
    try { a = await api('GET', '/api/analytics', undefined, S); } catch (e) { toast(e.message); return; }
    const t = a.totals, k = clear($('kpis'));
    const kpi = (v, l, s, bg) => { const d = el('div', { class: 'kpi' }, k); if (bg) d.style.background = bg; el('div', { class: 'v' }, d, v); el('div', { class: 'l' }, d, l); if (s) el('div', { class: 's' }, d, s); };
    kpi(fmtNum(t.open), 'Open bookings', `${t.pending} waiting for a van`, t.pending ? 'var(--sun)' : null);
    kpi(fmtNum(t.collected), 'Pickups completed', `${t.handedOver} handed to recycler`);
    kpi(fmtNum(t.devicesCollected), 'Devices collected');
    kpi(fmtNum(t.kgCollected) + ' kg', 'Weight recorded', t.kgMissing ? `${t.kgMissing} pickup(s) without a weight` : 'all pickups weighed');
    kpi(`${t.wipeDone}/${t.wipeRequested}`, 'Data wipes done / requested', t.wipePending ? `${t.wipePending} collected, wipe pending` : null, t.wipePending ? 'var(--sun)' : null);
    kpi(t.medianHoursToCollect == null ? '–' : t.medianHoursToCollect.toFixed(1) + ' h', 'Median booking → collection');
    kpi(t.completionRate == null ? '–' : Math.round(t.completionRate * 100) + '%', 'Completion rate', `${t.cancelled} cancelled`);
    kpi(fmtNum(t.awaitingHandover), 'Awaiting hand-over', null, t.awaitingHandover ? 'var(--lilac)' : null);
    $('n-await').hidden = !t.awaitingHandover; $('n-await').textContent = t.awaitingHandover;
    ETCharts.columns(clear($('ch-days')), 'Bookings and collections · last 30 days', a.byDay,
      [{ key: 'booked', label: 'Booked', color: '#257de0' }, { key: 'collected', label: 'Collected', color: '#f47230' }]);
    ETCharts.hbars(clear($('ch-cats')), 'Devices collected by category', a.byCategory.map(c => ({ label: c.category, value: c.devices })), '#257de0', 'devices');
    ETCharts.hbars(clear($('ch-areas')), 'Bookings by area', a.byArea.slice(0, 10).map(x => ({ label: x.area, value: x.bookings, note: `${x.collected} collected` })), '#257de0', 'bookings');
    const vb = clear($('vans-tbl'));
    if (!a.vans.length) el('p', { class: 'empty' }, vb, 'No collections yet.');
    else { const tb = el('table', { class: 'data' }, vb); const h = tb.createTHead().insertRow(); ['Van', 'Pickups', 'Kg'].forEach((x, i) => el('th', { class: i ? 'num' : '' }, h, x));
      const bd = tb.createTBody(); a.vans.forEach(v => { const r = bd.insertRow(); [v.van, v.collected, v.kg].forEach((x, i) => { const c = r.insertCell(); c.textContent = x; if (i) c.className = 'num'; }); }); }
    if (me.role === 'admin') {
      try {
        const s = await api('GET', '/api/system', undefined, S), box = clear($('sys'));
        $('sys-h').hidden = false;
        const b = s.backup;
        const line = (kk, v, cls) => { const p = el('p', { class: 'small ' + (cls || ''), style: 'margin:3px 0' }, box); el('b', {}, p, kk + ': '); p.appendChild(document.createTextNode(v)); };
        line('Version', s.version); line('Uptime', Math.round(s.uptimeS / 3600) + ' h'); line('Database', (s.dbBytes / 1024).toFixed(0) + ' KB · SQLite ' + s.sqlite);
        const stale = !b || (Date.now() / 1000 - b.at > 36 * 3600);
        line('Last backup', b ? `${ago(b.at)} · ${b.ok ? 'OK' : 'FAILED'} ${b.key ? '· ' + b.key : ''}` : 'none recorded yet', stale || (b && !b.ok) ? 'err' : 'okmsg');
        line('Live connections', s.liveStreams);
      } catch (e) { /* not admin */ }
    }
  }

  // ---------------------------------------------------------------- bookings
  $('f-status').querySelectorAll('button').forEach(b => b.onclick = () => {
    statusFilter = b.dataset.v; $('f-status').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b ? 'true' : 'false')); renderBookings();
  });
  ['f-q', 'f-area', 'f-wipe'].forEach(id => $(id).addEventListener('input', renderBookings));
  function filtered() {
    const q = $('f-q').value.trim().toLowerCase(), area = $('f-area').value, wipeOnly = $('f-wipe').checked, sts = statusFilter ? statusFilter.split(',') : null;
    return [...bookings.values()].filter(b => (!sts || sts.includes(b.status)) && (!area || b.area === area)
      && (!wipeOnly || (b.dataDeletion && b.wipeStatus !== 'done'))
      && (!q || [b.id, b.area, b.certNo, b.note, b.manifestId].some(x => x && x.toLowerCase().includes(q)))).sort((a, b) => b.createdAt - a.createdAt);
  }
  function renderBookings() {
    const areas = [...new Set([...bookings.values()].map(b => b.area).filter(Boolean))].sort();
    const sel = $('f-area'), cur = sel.value;
    if (sel.options.length - 1 !== areas.length) { while (sel.options.length > 1) sel.remove(1); areas.forEach(a => el('option', { value: a }, sel, a)); sel.value = cur; }
    const open = [...bookings.values()].filter(b => b.status === 'pending' || b.status === 'assigned').length;
    $('n-open').hidden = !open; $('n-open').textContent = open;
    if (tab !== 'bookings') return;
    const tb = clear($('tbl').tBodies[0]), rows = filtered();
    for (const b of rows) {
      const tr = tb.insertRow();
      const c = (v, cls) => { const td = tr.insertCell(); if (v instanceof Node) td.appendChild(v); else td.textContent = v; if (cls) td.className = cls; return td; };
      c(b.id, 'mono'); c(fmtTime(b.createdAt)); c(b.area || '–'); c(`${total(b.devices)}`, 'num').title = Object.entries(b.devices).map(([k, n]) => `${n} × ${k}`).join('\n');
      c(SLOT_LABEL[b.slot]);
      c(!b.dataDeletion ? '—' : b.wipeStatus === 'done' ? '✓ done' : 'pending', 'wipe ' + (b.dataDeletion ? b.wipeStatus : ''));
      const st = el('span', { class: 'status ' + b.status }, null, STATUS_LABEL[b.status]); c(st);
      c(b.van ? 'Van ' + b.van : '–');
      const act = c(document.createElement('div')); act.firstChild.className = 'row'; const row = act.firstChild;
      if (b.status === 'pending' || b.status === 'assigned') {
        const vs = el('select', { 'aria-label': 'Van for ' + b.id, style: 'padding:5px;border:2px solid var(--ink);border-radius:8px' }, row);
        el('option', { value: '' }, vs, b.van ? 'Van ' + b.van : 'Assign…');
        for (let i = 1; i <= 12; i++) if (i !== b.van) el('option', { value: i }, vs, 'Van ' + i);
        vs.onchange = () => vs.value && patch(b, { status: 'assigned', van: +vs.value, source: 'ops' });
        if (b.status === 'assigned') el('button', { type: 'button', class: 'btn small', on: { click: () => patch(b, { status: 'pending', source: 'ops' }) } }, row, 'Release');
        el('button', { type: 'button', class: 'btn small lime', on: { click: () => collect(b) } }, row, 'Collected…');
        el('button', { type: 'button', class: 'btn small', on: { click: () => cancel(b) } }, row, 'Cancel');
      }
      if (b.certNo) el('a', { class: 'btn small', href: `/api/bookings/${b.id}/certificate.pdf`, target: '_blank', rel: 'noopener' }, row, 'Record');
      if (b.cancelReason) el('span', { class: 'tiny muted' }, row, b.cancelReason);
      tr.onclick = e => { if (omap && !e.target.closest('button,select,a')) omap.easeTo({ center: [b.lon, b.lat], zoom: 15 }); };
    }
    if (!rows.length) { const td = tb.insertRow().insertCell(); td.colSpan = 9; td.className = 'empty'; td.textContent = 'No bookings match.'; }
    mapUpdate();
  }
  function mapUpdate() {
    if (tab !== 'bookings') return;
    if (!omap) {
      omap = new maplibregl.Map({ container: 'omap', style: STYLE, center: [74.87, 32.72], zoom: 12, attributionControl: { compact: true } });
      centre().then(c => c && omap.jumpTo({ center: [c.lon, c.lat], zoom: 12 }));
      api('GET', '/api/vans', undefined, S).then(vs => vs.forEach(showVan)).catch(() => {});
    }
    setTimeout(() => omap.resize(), 0);
    for (const b of bookings.values()) {
      const show = b.status === 'pending' || b.status === 'assigned', color = b.status === 'pending' ? '#F2603C' : '#257de0';
      let mk = omarkers.get(b.id);
      if (mk && (!show || mk._c !== color)) { mk.remove(); omarkers.delete(b.id); mk = null; }
      if (show && !mk) { mk = new maplibregl.Marker({ color, scale: .8 }).setLngLat([b.lon, b.lat]).setPopup(new maplibregl.Popup({ offset: 20 }).setText(`${b.id} · ${total(b.devices)} items · ${STATUS_LABEL[b.status]}`)).addTo(omap); mk._c = color; omarkers.set(b.id, mk); }
    }
  }
  function showVan(v) {
    if (!omap || Date.now() / 1000 - v.updated_at > 900) return;
    let mk = vanMarkers.get(v.van);
    if (!mk) { const e = document.createElement('div'); e.className = 'van-pin'; e.textContent = v.van; e.style.color = '#fff'; e.style.fontWeight = '900'; mk = new maplibregl.Marker({ element: e }).setLngLat([v.lon, v.lat]).addTo(omap); vanMarkers.set(v.van, mk); }
    else mk.setLngLat([v.lon, v.lat]);
  }
  const patch = (b, body) => api('PATCH', '/api/bookings/' + b.id, body, S).then(nb => { bookings.set(nb.id, nb); renderBookings(); }).catch(e => toast(e.message));
  let cur = null;
  function collect(b) { cur = b; $('dc-title').textContent = 'Mark collected · ' + b.id; $('dc-kg').value = ''; $('dc-wipe').value = ''; $('dc-wipe-box').hidden = !b.dataDeletion; $('dc-err').textContent = ''; $('dlg-collect').showModal(); }
  $('dc-ok').onclick = async e => {
    e.preventDefault();
    const body = {}; if ($('dc-kg').value !== '') body.weightKg = +$('dc-kg').value; if ($('dc-wipe').value) body.wipeMethod = $('dc-wipe').value;
    try { const nb = await api('POST', `/api/bookings/${cur.id}/collect`, body, S); bookings.set(nb.id, nb); $('dlg-collect').close(); renderBookings(); toast('Collected · record ' + nb.certNo); }
    catch (err) { $('dc-err').textContent = err.message; }
  };
  function cancel(b) { cur = b; $('dx-title').textContent = 'Cancel ' + b.id; $('dx-reason').value = ''; $('dx-err').textContent = ''; $('dlg-cancel').showModal(); }
  $('dx-ok').onclick = async e => {
    e.preventDefault();
    try { const nb = await api('POST', `/api/bookings/${cur.id}/cancel`, { reason: $('dx-reason').value }, S); bookings.set(nb.id, nb); $('dlg-cancel').close(); renderBookings(); toast('Cancelled'); }
    catch (err) { $('dx-err').textContent = err.message; }
  };

  // ---------------------------------------------------------------- hand-over
  const picked = new Set();
  async function handover() {
    const tb = clear($('ho-tbl').tBodies[0]);
    const ready = [...bookings.values()].filter(b => b.status === 'collected').sort((a, b) => a.collectedAt - b.collectedAt);
    for (const id of [...picked]) if (!ready.some(b => b.id === id)) picked.delete(id);
    for (const b of ready) {
      const tr = tb.insertRow();
      const cb = el('input', { type: 'checkbox', 'aria-label': 'Select ' + b.id }); cb.checked = picked.has(b.id);
      cb.onchange = () => { cb.checked ? picked.add(b.id) : picked.delete(b.id); hoSummary(); };
      tr.insertCell().appendChild(cb);
      [[b.id, 'mono'], [fmtTime(b.collectedAt)], [String(total(b.devices)), 'num'], [b.weightKg != null ? String(b.weightKg) : '–', 'num'],
        [!b.dataDeletion ? '—' : b.wipeStatus === 'done' ? '✓' : 'PENDING', 'wipe ' + (b.dataDeletion ? b.wipeStatus : '')], [b.certNo || '', 'mono']]
        .forEach(([v, cls]) => { const td = tr.insertCell(); td.textContent = v; if (cls) td.className = cls; });
    }
    if (!ready.length) { const td = tb.insertRow().insertCell(); td.colSpan = 7; td.className = 'empty'; td.textContent = 'Nothing waiting — collected bookings appear here.'; }
    $('ho-all').checked = ready.length && picked.size === ready.length;
    $('ho-all').onchange = () => { ready.forEach(b => $('ho-all').checked ? picked.add(b.id) : picked.delete(b.id)); handover(); };
    hoSummary();
    try {
      const ms = await api('GET', '/api/manifests', undefined, S), mt = clear($('mf-tbl').tBodies[0]);
      for (const m of ms) {
        const tr = mt.insertRow();
        [[m.id, 'mono'], [fmtTime(m.created_at)], [m.recycler], [m.recycler_reg || '–'], [m.booking_count, 'num'], [m.total_kg.toFixed(1), 'num'], [m.created_by]]
          .forEach(([v, cls]) => { const td = tr.insertCell(); td.textContent = v; if (cls) td.className = cls; });
        el('a', { class: 'btn small', href: `/api/manifests/${m.id}.pdf`, target: '_blank', rel: 'noopener' }, tr.insertCell(), 'PDF');
      }
      if (!ms.length) { const td = mt.insertRow().insertCell(); td.colSpan = 8; td.className = 'empty'; td.textContent = 'No manifests yet.'; }
    } catch (e) { toast(e.message); }
  }
  function hoSummary() {
    const sel = [...picked].map(id => bookings.get(id)).filter(Boolean);
    const kg = sel.reduce((a, b) => a + (b.weightKg || 0), 0), dev = sel.reduce((a, b) => a + total(b.devices), 0);
    const pend = sel.filter(b => b.dataDeletion && b.wipeStatus !== 'done').length;
    $('ho-sum').textContent = sel.length ? `${sel.length} booking(s) · ${dev} devices · ${kg.toFixed(1)} kg recorded${pend ? ` · ⚠ ${pend} wipe(s) still pending` : ''}` : 'Select collected bookings on the left.';
    $('ho-ok').disabled = !sel.length;
  }
  $('ho-form').onsubmit = async e => {
    e.preventDefault(); $('ho-err').textContent = '';
    try {
      const r = await api('POST', '/api/manifests', { bookingIds: [...picked], recycler: $('ho-rec').value, recyclerReg: $('ho-reg').value, vehicle: $('ho-veh').value, note: $('ho-note').value }, S);
      picked.clear(); ['ho-rec', 'ho-reg', 'ho-veh', 'ho-note'].forEach(id => $(id).value = '');
      toast(`Manifest ${r.id} created`); window.open(`/api/manifests/${r.id}.pdf`, '_blank', 'noopener');
      await load(); handover();
    } catch (err) { $('ho-err').textContent = err.message; }
  };

  // ---------------------------------------------------------------- audit
  let events = [];
  async function audit() {
    try { events = await api('GET', '/api/events?limit=500', undefined, S); } catch (e) { toast(e.message); return; }
    renderAudit();
  }
  function renderAudit() {
    const q = $('au-q').value.trim().toLowerCase(), tb = clear($('au-tbl').tBodies[0]);
    for (const ev of events) {
      const detail = Object.entries(ev.payload).map(([k, v]) => `${k}: ${typeof v === 'object' ? JSON.stringify(v) : v}`).join(' · ');
      if (q && ![ev.actor, ev.kind, detail].some(x => (x || '').toLowerCase().includes(q))) continue;
      const tr = tb.insertRow();
      [[fmtTime(ev.at)], [ev.actor || '–'], [ev.kind, 'mono'], [detail, 'small']].forEach(([v, cls]) => { const td = tr.insertCell(); td.textContent = v; if (cls) td.className = cls; });
    }
  }
  $('au-q').addEventListener('input', renderAudit); $('au-refresh').onclick = audit;

  // ---------------------------------------------------------------- team (admin)
  async function team() {
    let users;
    try { users = await api('GET', '/api/users', undefined, S); } catch (e) { toast(e.message); return; }
    const tb = clear($('tm-tbl').tBodies[0]);
    for (const u of users) {
      const tr = tb.insertRow();
      const td0 = tr.insertCell(); td0.textContent = u.username; td0.className = 'mono';
      const rs = el('select', { 'aria-label': 'Role of ' + u.username, style: 'padding:5px;border:2px solid var(--ink);border-radius:8px' }, tr.insertCell());
      ['driver', 'dispatcher', 'admin'].forEach(r => { const o = el('option', { value: r }, rs, r); if (r === u.role) o.selected = true; });
      rs.disabled = u.username === me.user;
      rs.onchange = () => upd(u, { role: rs.value });
      el('span', { class: 'status ' + (u.disabled ? 'cancelled' : 'collected') }, tr.insertCell(), u.disabled ? 'disabled' : 'active');
      tr.insertCell().textContent = u.last_login ? fmtTime(u.last_login) : 'never';
      const act = el('div', { class: 'row' }, tr.insertCell());
      if (u.username !== me.user) {
        el('button', { type: 'button', class: 'btn small', on: { click: () => upd(u, { disabled: !u.disabled }) } }, act, u.disabled ? 'Enable' : 'Disable');
        el('button', { type: 'button', class: 'btn small', on: { click: () => { const pw = genPw(); if (confirm(`Reset ${u.username}'s password to:\n\n${pw}\n\nShare it privately. They'll be signed out everywhere.`)) upd(u, { password: pw }); } } }, act, 'Reset password');
      } else el('span', { class: 'tiny muted' }, act, 'you');
    }
  }
  const upd = (u, body) => api('PATCH', '/api/users/' + u.id, body, S).then(() => { toast('Saved'); team(); }).catch(e => { toast(e.message); team(); });
  function genPw() {
    const a = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789', r = crypto.getRandomValues(new Uint32Array(16));
    return Array.from(r, x => a[x % a.length]).join('').replace(/(.{4})(?!$)/g, '$1-');
  }
  $('tm-gen').onclick = () => { $('tm-pw').value = genPw(); };
  $('tm-form').onsubmit = async e => {
    e.preventDefault(); $('tm-err').textContent = '';
    try { await api('POST', '/api/users', { username: $('tm-user').value.trim().toLowerCase(), role: $('tm-role').value, password: $('tm-pw').value }, S);
      toast('Account created'); $('tm-user').value = ''; $('tm-pw').value = ''; team(); }
    catch (err) { $('tm-err').textContent = err.message; }
  };
  $('reset-btn').onclick = async () => {
    const typed = prompt('This deletes ALL bookings, manifests and van positions. Type RESET to confirm.');
    if (typed !== 'RESET') return;
    try { await api('POST', '/api/reset', { confirm: 'RESET' }, S); toast('All operational data deleted'); load(); } catch (e) { toast(e.message); }
  };

  // ---------------------------------------------------------------- data + live
  function load() { return api('GET', '/api/bookings', undefined, S).then(list => { bookings.clear(); list.forEach(b => bookings.set(b.id, b)); renderBookings(); }); }
  let refreshT = null;
  const soon = () => { clearTimeout(refreshT); refreshT = setTimeout(() => { if (tab === 'overview') overview(); if (tab === 'handover') handover(); }, 600); };
  api('GET', '/api/me', undefined, S).then(m => {
    me = m; $('who').textContent = `${m.user || ''} · ${m.role}`; $('tab-team').hidden = m.role !== 'admin';
    return load();
  }).then(() => {
    const want = location.hash.slice(1);
    go(['overview', 'bookings', 'handover', 'audit', 'team'].includes(want) && (want !== 'team' || me.role === 'admin') ? want : 'overview');
  }).catch(e => toast(e.message));
  stream('/api/stream', {
    booking: b => { bookings.set(b.id, b); renderBookings(); soon(); },
    van: v => showVan(v),
    reset: () => { bookings.clear(); renderBookings(); soon(); },
    onstate: ok => { $('conn').textContent = ok ? '● live' : '○ reconnecting'; }
  });
})();
