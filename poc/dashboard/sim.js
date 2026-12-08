/*
 * EcoTrace Digital Twin — simulation engine (proof of concept).
 *
 * Agent-based, discrete-time (1 step = 1 day) model of a household e-waste collection network.
 * Every simulated household is a bootstrap resample of a real survey respondent, so behaviour
 * comes from the survey; everything the survey does not measure is an explicit, editable
 * ASSUMPTION (see DEFAULTS.assumptions and the "Assumptions" tab).
 *
 * Runs in the browser (window.EcoSim) and in Node (module.exports) for tests.
 */
(function (root) {
  'use strict';

  // ---------------------------------------------------------------- RNG (seeded, reproducible)
  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function gaussian(rng) { // Box–Muller
    const u = Math.max(rng(), 1e-12), v = rng();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  }
  const randInt = (rng, lo, hi) => lo + Math.floor(rng() * (hi - lo + 1));

  // ---------------------------------------------------------------- parameters
  const DEFAULTS = {
    // Scenario levers (what a planner changes)
    centres: 3,              // number of drop-off collection centres
    placement: 'kmeans',     // 'kmeans' (optimised on household locations) | 'random'
    doorstep: false,         // free doorstep pickup service offered?
    vans: 1,                 // doorstep pickup vehicles
    pickupsPerVanDay: 10,    // pickups one van can complete per day
    cash: false,             // instant cash / UPI payment
    dataDeletion: false,     // certified secure data deletion
    exchange: false,         // exchange offers / shopping discounts
    awareness: false,        // awareness campaign ("where to recycle", environmental message)

    // Simulation settings
    households: 2000,
    horizonDays: 90,
    runs: 20,
    seed: 42,

    // ASSUMPTIONS — not measured by the survey. Editable in the dashboard.
    assumptions: {
      areaKm: 10,                 // side of the square service area (synthetic geography)
      clusters: 6,                // residential clusters in the synthetic area
      clusterShare: 0.8,          // share of households living in clusters (rest spread uniformly)
      clusterSpreadKm: 0.8,       // std-dev of a cluster, km
      roadFactor: 1.3,            // road distance / straight-line distance
      pWillingness: {             // P(hand in devices within horizon | stated willingness)
        'Definitely yes': 0.8,
        'Probably yes': 0.5,
        'Not sure': 0.25,
        'Probably not': 0.1,
        'Definitely not': 0.0,
      },
      liftPerMotivator: 0.25,     // relative lift per stated motivator the scenario offers
      barrierLift: 0.5,           // relative lift when the scenario removes the stated main barrier
      maxP: 0.95,                 // cap on any household's participation probability
      doorstepPrefMaxKm: 0.5,     // max travel for people who answered "Prefer doorstep pickup"
      unknownDistanceKm: 1,       // max travel for distance answers the model cannot parse
      notSureDevices: [1, 2],     // devices stored by people who answered "Not sure"
      patienceDays: 7,            // doorstep requests not served within this many days are cancelled
      nearbyKm: 1,                // "Nearby collection centres" motivator met if a centre is this close
    },
  };

  // Survey answer -> scenario lever. Answers not listed here have no modelled effect.
  const MOTIVATOR_LEVER = {
    'Instant cash / UPI payment': s => s.cash,
    'Free doorstep collection': s => s.doorstep,
    'Secure personal data deletion': s => s.dataDeletion,
    'Exchange offers or shopping discounts': s => s.exchange,
    'Environmental protection': s => s.awareness,
    'Nearby collection centres': (s, hh) => hh.nearestKm <= s.assumptions.nearbyKm,
  };
  const BARRIER_LEVER = {
    'I am concerned about personal data': s => s.dataDeletion,
    'I do not know where to recycle them': s => s.awareness,
    'They still have resale value': s => s.cash || s.exchange,
    'Collection centres are too far away': (s, hh) => s.doorstep || hh.nearestKm <= s.assumptions.nearbyKm,
  };

  function mergeParams(p) {
    const out = Object.assign({}, DEFAULTS, p || {});
    out.assumptions = Object.assign({}, DEFAULTS.assumptions, (p && p.assumptions) || {});
    out.assumptions.pWillingness = Object.assign({}, DEFAULTS.assumptions.pWillingness,
      (p && p.assumptions && p.assumptions.pWillingness) || {});
    return out;
  }

  // ---------------------------------------------------------------- survey answer parsing
  function parseRange(text) {
    const nums = (text.match(/\d+(\.\d+)?/g) || []).map(Number);
    return nums;
  }
  function devicesFor(answer, rng, A) {
    if (!answer || /none/i.test(answer)) return 0;
    if (/not sure/i.test(answer)) return randInt(rng, A.notSureDevices[0], A.notSureDevices[1]);
    const n = parseRange(answer);
    if (n.length >= 2) return randInt(rng, n[0], n[1]);
    if (n.length === 1) return /more|above|\+/i.test(answer) ? n[0] + 1 : n[0];
    return randInt(rng, A.notSureDevices[0], A.notSureDevices[1]);
  }
  function maxTravelKm(answer, A) {
    if (!answer) return A.unknownDistanceKm;
    if (/doorstep/i.test(answer)) return A.doorstepPrefMaxKm;
    const n = parseRange(answer);
    if (!n.length) return A.unknownDistanceKm;
    const top = Math.max.apply(null, n);
    return /more|above|beyond|\+/i.test(answer) ? top * 1.5 : top;
  }
  function prefersDoorstep(rec) {
    return /doorstep/i.test(rec.channel || '') || /doorstep/i.test(rec.distance || '');
  }

  // ---------------------------------------------------------------- geography
  function makeHouseholds(n, respondents, rng, A) {
    const L = A.areaKm;
    const centres = [];
    for (let c = 0; c < A.clusters; c++) {
      centres.push([L * (0.15 + 0.7 * rng()), L * (0.15 + 0.7 * rng())]);
    }
    const clamp = v => Math.min(L, Math.max(0, v));
    const hh = [];
    for (let i = 0; i < n; i++) {
      let x, y;
      if (rng() < A.clusterShare && centres.length) {
        const c = centres[Math.floor(rng() * centres.length)];
        x = clamp(c[0] + gaussian(rng) * A.clusterSpreadKm);
        y = clamp(c[1] + gaussian(rng) * A.clusterSpreadKm);
      } else {
        x = rng() * L; y = rng() * L;
      }
      const rec = respondents[Math.floor(rng() * respondents.length)];
      hh.push({
        i, x, y, respondentId: rec.id, rec,
        devices: devicesFor(rec.stored, rng, A),
        maxKm: maxTravelKm(rec.distance, A),
        prefersDoorstep: prefersDoorstep(rec),
      });
    }
    return hh;
  }

  const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);

  function placeCentres(k, hh, method, rng, A) {
    if (k <= 0) return [];
    const pts = hh.filter(h => h.devices > 0);
    if (!pts.length || method === 'random') {
      return Array.from({ length: k }, (_, j) => ({ id: j + 1, x: rng() * A.areaKm, y: rng() * A.areaKm }));
    }
    // k-means++ initialisation, then Lloyd iterations: minimises mean squared distance to nearest centre.
    const cs = [Object.assign({}, pts[Math.floor(rng() * pts.length)])];
    while (cs.length < k) {
      const d2 = pts.map(p => Math.min.apply(null, cs.map(c => (p.x - c.x) ** 2 + (p.y - c.y) ** 2)));
      const total = d2.reduce((a, b) => a + b, 0);
      let r = rng() * total, j = 0;
      while (j < pts.length - 1 && (r -= d2[j]) > 0) j++;
      cs.push({ x: pts[j].x, y: pts[j].y });
    }
    for (let iter = 0; iter < 30; iter++) {
      const sx = new Array(k).fill(0), sy = new Array(k).fill(0), sn = new Array(k).fill(0);
      for (const p of pts) {
        let best = 0, bd = Infinity;
        cs.forEach((c, j) => { const d = (p.x - c.x) ** 2 + (p.y - c.y) ** 2; if (d < bd) { bd = d; best = j; } });
        sx[best] += p.x; sy[best] += p.y; sn[best]++;
      }
      cs.forEach((c, j) => { if (sn[j]) { c.x = sx[j] / sn[j]; c.y = sy[j] / sn[j]; } });
    }
    return cs.map((c, j) => ({ id: j + 1, x: c.x, y: c.y }));
  }

  // Nearest-neighbour tour from the depot and back; returns straight-line km.
  function tourKm(depot, stops) {
    let km = 0, cur = depot;
    const left = stops.slice();
    while (left.length) {
      let bi = 0, bd = Infinity;
      left.forEach((s, j) => { const d = dist(cur, s); if (d < bd) { bd = d; bi = j; } });
      km += bd; cur = left[bi]; left.splice(bi, 1);
    }
    return km + dist(cur, depot);
  }

  // ---------------------------------------------------------------- one run
  function simulateOnce(params, respondents, seed) {
    const P = params, A = P.assumptions, rng = mulberry32(seed);
    const T = P.horizonDays;
    const hh = makeHouseholds(P.households, respondents, rng, A);
    const centres = placeCentres(P.centres, hh, P.placement, rng, A);
    const depot = { x: A.areaKm / 2, y: A.areaKm / 2 };

    // Channel access + decision
    const requests = [];
    for (const h of hh) {
      h.nearestKm = Infinity; h.centre = null;
      for (const c of centres) {
        const d = dist(h, c) * A.roadFactor;
        if (d < h.nearestKm) { h.nearestKm = d; h.centre = c.id; }
      }
      if (h.devices === 0) { h.outcome = 'no-devices'; continue; }

      const canDrop = h.nearestKm <= h.maxKm;
      if (P.doorstep && (h.prefersDoorstep || !canDrop)) h.channel = 'doorstep';
      else if (canDrop) h.channel = 'dropoff';
      else { h.outcome = 'no-access'; continue; }

      const base = A.pWillingness[h.rec.willingness] != null ? A.pWillingness[h.rec.willingness] : A.pWillingness['Not sure'];
      const matched = (h.rec.motivators || []).filter(m => MOTIVATOR_LEVER[m] && MOTIVATOR_LEVER[m](P, h)).length;
      const barrierFixed = BARRIER_LEVER[h.rec.barrier] ? BARRIER_LEVER[h.rec.barrier](P, h) : false;
      h.p = Math.min(A.maxP, base * (1 + A.liftPerMotivator * matched + (barrierFixed ? A.barrierLift : 0)));
      h.matchedMotivators = matched; h.barrierFixed = barrierFixed;

      if (rng() >= h.p) { h.outcome = 'declined'; continue; }
      h.day = Math.floor(rng() * T);
      if (h.channel === 'dropoff') { h.outcome = 'dropoff'; }
      else { h.outcome = 'waiting'; requests.push(h); }
    }

    // Daily doorstep operations: FIFO queue, fixed daily capacity, patience-based cancellation.
    const daily = { doorstep: new Array(T).fill(0), dropoff: new Array(T).fill(0), queue: new Array(T).fill(0) };
    for (const h of hh) if (h.outcome === 'dropoff') daily.dropoff[h.day] += h.devices;
    requests.sort((a, b) => a.day - b.day || a.i - b.i);
    const capacity = P.doorstep ? P.vans * P.pickupsPerVanDay : 0;
    const queue = [];
    let next = 0, fleetKm = 0;
    const waits = [];
    for (let d = 0; d < T; d++) {
      while (next < requests.length && requests[next].day === d) queue.push(requests[next++]);
      // cancel requests that have waited past patience
      for (let j = queue.length - 1; j >= 0; j--) {
        if (d - queue[j].day > A.patienceDays) { queue[j].outcome = 'cancelled'; queue.splice(j, 1); }
      }
      const served = queue.splice(0, capacity);
      for (const h of served) {
        h.outcome = 'doorstep'; h.waitDays = d - h.day; waits.push(h.waitDays);
        daily.doorstep[d] += h.devices;
      }
      // routing: sweep by angle around depot, one contiguous slice per van
      if (served.length) {
        served.sort((a, b) => Math.atan2(a.y - depot.y, a.x - depot.x) - Math.atan2(b.y - depot.y, b.x - depot.x));
        const per = Math.ceil(served.length / P.vans);
        for (let v = 0; v < P.vans; v++) {
          const stops = served.slice(v * per, (v + 1) * per);
          if (stops.length) fleetKm += tourKm(depot, stops) * A.roadFactor;
        }
      }
      daily.queue[d] = queue.length;
    }
    for (const h of queue) h.outcome = 'backlog';

    // Metrics
    const count = o => hh.filter(h => h.outcome === o).length;
    const withDevices = hh.filter(h => h.devices > 0);
    const stored = withDevices.reduce((a, h) => a + h.devices, 0);
    const devDoor = hh.filter(h => h.outcome === 'doorstep').reduce((a, h) => a + h.devices, 0);
    const devDrop = hh.filter(h => h.outcome === 'dropoff').reduce((a, h) => a + h.devices, 0);
    const nDoor = count('doorstep'), nDrop = count('dropoff');
    const consumerKm = hh.filter(h => h.outcome === 'dropoff').reduce((a, h) => a + 2 * h.nearestKm, 0);
    waits.sort((a, b) => a - b);

    const metrics = {
      householdsWithDevices: withDevices.length,
      storedDevices: stored,
      participants: nDoor + nDrop,
      participationRate: withDevices.length ? (nDoor + nDrop) / withDevices.length : 0,
      devicesCollected: devDoor + devDrop,
      recoveryRate: stored ? (devDoor + devDrop) / stored : 0,
      devicesDoorstep: devDoor,
      devicesDropoff: devDrop,
      doorstepRequests: requests.length,
      doorstepServed: nDoor,
      cancelled: count('cancelled'),
      backlog: count('backlog'),
      meanWaitDays: waits.length ? waits.reduce((a, b) => a + b, 0) / waits.length : 0,
      p90WaitDays: waits.length ? waits[Math.min(waits.length - 1, Math.floor(0.9 * waits.length))] : 0,
      fleetKm,
      fleetKmPerDevice: devDoor ? fleetKm / devDoor : 0,
      consumerKm,
      noAccess: count('no-access'),
      declined: count('declined'),
    };
    return { metrics, daily, households: hh, centres, depot };
  }

  // ---------------------------------------------------------------- Monte Carlo wrapper
  function quantile(sorted, q) {
    if (!sorted.length) return 0;
    const pos = (sorted.length - 1) * q, lo = Math.floor(pos), hi = Math.ceil(pos);
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
  }

  function simulate(userParams, respondents) {
    if (!respondents || !respondents.length) throw new Error('No survey respondents supplied');
    const P = mergeParams(userParams);
    const runs = [];
    for (let r = 0; r < P.runs; r++) runs.push(simulateOnce(P, respondents, (P.seed + r * 1013) >>> 0));

    const stats = {};
    for (const k of Object.keys(runs[0].metrics)) {
      const vals = runs.map(x => x.metrics[k]).sort((a, b) => a - b);
      stats[k] = { mean: vals.reduce((a, b) => a + b, 0) / vals.length, p5: quantile(vals, 0.05), p95: quantile(vals, 0.95) };
    }
    const T = P.horizonDays, meanDaily = {};
    for (const s of ['doorstep', 'dropoff', 'queue']) {
      meanDaily[s] = Array.from({ length: T }, (_, d) => runs.reduce((a, x) => a + x.daily[s][d], 0) / runs.length);
    }
    return { params: P, stats, daily: meanDaily, sample: runs[0], runs: runs.length };
  }

  const api = { DEFAULTS, simulate, simulateOnce, mergeParams, mulberry32, maxTravelKm, devicesFor, tourKm, quantile,
    MOTIVATOR_LEVER, BARRIER_LEVER };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.EcoSim = api;
})(typeof window !== 'undefined' ? window : globalThis);
