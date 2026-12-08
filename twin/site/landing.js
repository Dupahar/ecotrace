(function () {
  'use strict';
  const { $, api, fmtNum, fmtDate } = window.ET;
  function countUp(node, to, decimals) {
    const start = performance.now(), dur = 900;
    const step = now => {
      const k = Math.min(1, (now - start) / dur), v = to * (1 - Math.pow(1 - k, 3));
      node.textContent = decimals ? v.toFixed(decimals) : fmtNum(Math.round(v));
      if (k < 1) requestAnimationFrame(step);
    };
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) node.textContent = decimals ? to.toFixed(decimals) : fmtNum(to);
    else requestAnimationFrame(step);
  }
  api('GET', '/api/public/stats').then(s => {
    countUp($('s-pickups'), s.pickupsCompleted); countUp($('s-devices'), s.devicesCollected);
    countUp($('s-kg'), s.kgCollected, s.kgCollected % 1 ? 1 : 0); countUp($('s-wipes'), s.wipesDone);
    $('s-note').textContent = s.pickupsCompleted ? `Live from our booking system · since ${fmtDate(s.since)}.`
      : 'Live from our booking system. The pilot has just started — be one of the first pickups!';
  }).catch(() => { $('s-note').textContent = 'Live numbers are unavailable right now.'; });
  try {   // returning resident: link straight back to their booking(s)
    const mine = JSON.parse(localStorage.getItem('ecotrace-bookings') || '[]');
    if (mine.length) { const p = $('mybook'); p.hidden = false; p.innerHTML = ''; const a = document.createElement('a'); a.href = '/book#mine'; a.textContent = `You have ${mine.length} booking${mine.length > 1 ? 's' : ''} saved on this device — open →`; p.appendChild(a); }
  } catch (e) { /* storage blocked */ }
})();
