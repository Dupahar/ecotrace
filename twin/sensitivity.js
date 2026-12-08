/*
 * EcoTrace — one-at-a-time sensitivity analysis + survey-sampling (bootstrap) uncertainty.
 * Works as a Web Worker (postMessage in/out) and as a Node module (for tests).
 *
 * Every LOW/HIGH value below is a PLACEHOLDER range chosen to bracket the default; replace with
 * researched ranges. The analysis answers "which assumption moves the result most", not "what is true".
 */
(function (root) {
  'use strict';
  const T = root.TwinEngine || (typeof require !== 'undefined' ? require('./engine.js') : null);

  const PARAMS = [
    { key: 'pScale', label: 'Stated willingness → actual action (×)', low: 0.5, high: 1.5, base: 1, kind: 'pscale' },
    { key: 'liftPerMotivator', label: 'Lift per matched motivator', low: 0.1, high: 0.4, kind: 'behaviour' },
    { key: 'barrierLift', label: 'Lift when main barrier removed', low: 0.25, high: 0.75, kind: 'behaviour' },
    { key: 'patienceDays', label: 'Doorstep patience (days)', low: 1, high: 7, kind: 'behaviour' },
    { key: 'doorstepPrefMaxKm', label: 'Max travel if "prefer doorstep" (km)', low: 0.25, high: 1.5, kind: 'behaviour' },
    { key: 'roadFactor', label: 'Road / straight-line distance', low: 1.15, high: 1.5, kind: 'behaviour' },
    { key: 'vanSpeedKmh', label: 'Van speed (km/h)', low: 12, high: 25, kind: 'synthetic' },
    { key: 'serviceMinPerStop', label: 'Minutes per pickup', low: 4, high: 10, kind: 'synthetic' },
    { key: 'maxStopsPerTrip', label: 'Max stops per van trip', low: 6, high: 18, kind: 'synthetic' },
    { key: 'householdSpreadKm', label: 'Household spread around PIN (km)', low: 0.8, high: 2.0, kind: 'synthetic', regen: true },
  ];
  const METRICS = {
    devicesCollected: { label: 'Devices collected', fmt: v => Math.round(v).toLocaleString() },
    participation: { label: 'Household participation', fmt: v => (v * 100).toFixed(1) + '%' },
    unmet: { label: 'Unmet demand (households)', fmt: v => Math.round(v).toLocaleString() },
    meanWaitH: { label: 'Mean doorstep wait (h)', fmt: v => v.toFixed(1) },
    vanKm: { label: 'Van km', fmt: v => Math.round(v).toLocaleString() },
  };

  function oneRun(input, overrides, genSeed, simSeed, respondents) {
    const B = Object.assign({}, T.BEHAVIOUR, input.behaviour || {});
    const S = Object.assign({}, T.SYNTHETIC, input.synthetic || {});
    if (overrides.pScale != null) {
      B.pWillingness = {};
      for (const [k, v] of Object.entries(T.BEHAVIOUR.pWillingness)) B.pWillingness[k] = Math.min(1, v * overrides.pScale);
    }
    for (const [k, v] of Object.entries(overrides)) {
      if (k === 'pScale') continue;
      if (k in T.BEHAVIOUR) B[k] = v; else S[k] = v;
    }
    const gen = T.generateHouseholds(input.anchors, respondents || input.respondents,
      { seed: genSeed, households: input.households, buildings: input.buildings, synthetic: S, behaviour: B });
    const e = new T.Engine({ households: gen.households, projection: gen.projection, centres: input.centres, depot: input.depot,
      levers: input.levers, seed: simSeed, synthetic: S, behaviour: B });
    e.advance(input.days * 1440);
    const k = e.kpis();
    return { devicesCollected: k.devicesCollected, participation: k.participation, unmet: k.unmet + k.cancelled, meanWaitH: k.meanWaitH, vanKm: k.vanKm };
  }
  const mean = rs => { const o = {}; for (const m of Object.keys(rs[0])) o[m] = rs.reduce((a, r) => a + r[m], 0) / rs.length; return o; };

  function run(input, progress) {
    const reps = input.reps || 3, genSeed = input.seed || 42;
    const seeds = Array.from({ length: reps }, (_, i) => genSeed + 101 * i);
    const total = (1 + 2 * PARAMS.length) * reps + (input.bootstrap || 10);
    let done = 0;
    const tick = () => { done++; if (progress) progress(done, total); };
    const many = ov => mean(seeds.map(s => { const r = oneRun(input, ov, genSeed, s); tick(); return r; }));
    const base = many({});
    const rows = PARAMS.map(p => {
      const lo = many({ [p.key]: p.low }), hi = many({ [p.key]: p.high });
      return { key: p.key, label: p.label, low: p.low, high: p.high, kind: p.kind, lowRes: lo, highRes: hi };
    });
    // Survey-sampling uncertainty (bootstrap): draw a new "survey" of the same size from the respondents
    // with replacement, rebuild the population from it, and re-run. Wide spread = the sample is too small to pin results down.
    const boot = [], rng = T.mulberry32(genSeed + 9001), R = input.respondents;
    for (let i = 0; i < (input.bootstrap || 10); i++) {
      const resample = Array.from({ length: R.length }, () => R[Math.floor(rng() * R.length)]);
      boot.push(oneRun(input, {}, genSeed, seeds[0], resample)); tick();
    }
    return { base, rows, boot, reps, days: input.days, households: input.households };
  }

  const api = { run, PARAMS, METRICS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TwinSensitivity = api;

  // Web Worker entry point
  if (typeof WorkerGlobalScope !== 'undefined' && root instanceof WorkerGlobalScope) {
    root.onmessage = ev => {
      try {
        const out = run(ev.data, (d, n) => root.postMessage({ type: 'progress', done: d, total: n }));
        root.postMessage({ type: 'result', result: out });
      } catch (err) { root.postMessage({ type: 'error', message: String(err && err.message || err) }); }
    };
  }
})(typeof self !== 'undefined' ? self : globalThis);
