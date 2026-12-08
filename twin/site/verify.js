(function () {
  'use strict';
  const { $, el, clear, api, deviceSummary, fmtDate, fmtTime } = window.ET;
  async function check(raw) {
    const c = raw.trim().toUpperCase();
    const out = clear($('out'));
    if (!/^ET-[0-9A-F]{6}-[0-9A-F]{8}$/.test(c)) { el('div', { class: 'card bg-sun' }, out, 'That doesn’t look like an EcoTrace record number (ET-XXXXXX-XXXXXXXX).'); return; }
    history.replaceState(null, '', '/verify?c=' + c);
    try {
      const r = await api('GET', '/api/public/verify/' + c);
      if (!r.valid) {
        const card = el('div', { class: 'card bg-coral' }, out);
        el('h3', {}, card, '✗ Not a valid EcoTrace record');
        el('p', {}, card, 'No collection with this number exists, or the number was altered.');
        return;
      }
      const card = el('div', { class: 'card bg-lime' }, out);
      el('h3', {}, card, r.cancelled ? '⚠ Genuine number, but the booking was later cancelled' : '✓ Genuine EcoTrace record');
      const dl = el('div', { class: 'small' }, card);
      const line = (k, v) => { const p = el('p', { style: 'margin:4px 0' }, dl); el('b', {}, p, k + ': '); p.appendChild(document.createTextNode(v)); };
      line('Record', r.certNo);
      line('Collected', fmtTime(r.collectedAt));
      line('Items', deviceSummary(r.devices));
      line('Weight recorded', r.weightKg != null ? r.weightKg + ' kg' : 'not recorded');
      line('Data wipe', !r.dataDeletion ? 'not requested' : r.wipeStatus === 'done' ? `done ${fmtDate(r.wipeAt)} — ${r.wipeMethod}` : 'requested, pending');
      line('Recycler hand-over', r.handedOver ? `${r.handedOver.recycler}, ${fmtDate(r.handedOver.at)} (batch ${r.handedOver.batch})` : 'not yet handed over');
      el('p', { class: 'tiny', style: 'margin-top:10px' }, card, 'This is EcoTrace’s own record of a collection, not a government certificate. It contains no personal details.');
    } catch (e) { el('div', { class: 'card bg-sun' }, out, 'Could not check right now: ' + e.message); }
  }
  $('f').onsubmit = e => { e.preventDefault(); check($('c').value); };
  const q = new URLSearchParams(location.search).get('c');
  if (q) { $('c').value = q; check(q); }
})();
