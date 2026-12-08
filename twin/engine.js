/*
 * EcoTrace Live Twin — real-time discrete-event simulation engine.
 *
 * Clock: simulated minutes since day 0, 00:00 (local time).
 * Geography: real lon/lat; distances via a local equirectangular projection (accurate enough < ~100 km).
 *
 * DATA PROVENANCE
 *   SURVEY     household behaviour (willingness, motivators, barrier, stored devices, preferred channel,
 *              travel distance, device types owned) is a bootstrap resample of real respondents.
 *   GEOCODED   service-area anchors come from geocoding respondents' PIN codes at runtime.
 *   SYNTHETIC  everything in SYNTHETIC below. Placeholder values for a prototype, not measurements.
 *
 * Browser: window.TwinEngine · Node: module.exports
 */
(function (root) {
  'use strict';

  const SYNTHETIC = {
    householdsTotal: 3000,          // simulated households in the service area
    householdSpreadKm: 1.2,         // std-dev of household scatter around each PIN-code anchor
    buildingWeightMinM2: 30,        // household-placement weight = footprint area clamped to [min, max] m2
    buildingWeightMaxM2: 400,       //   (bigger buildings hold more households, up to a cap)
    horizonDays: 30,                // planning horizon used to turn probabilities into rates
    activeStartMin: 8 * 60,         // households make decisions between 08:00 ...
    activeEndMin: 21 * 60,          // ... and 21:00
    shiftStartMin: 9 * 60,          // van shift 09:00–18:00
    shiftEndMin: 18 * 60,
    centreOpenMin: 10 * 60,         // drop-off centres open 10:00–19:00
    centreCloseMin: 19 * 60,
    vanSpeedKmh: 18,                // average urban van speed
    consumerSpeedKmh: 15,           // average speed of a resident travelling to a centre
    serviceMinPerStop: 6,           // minutes per doorstep pickup
    maxStopsPerTrip: 12,
    vanCapacityDevices: 60,
    tickMin: 15,                    // dispatcher / cancellation check interval
    deviceKg: {                     // ILLUSTRATIVE placeholder weights per device type (kg) — replace with sourced values
      'Mobile phones': 0.2,
      'Laptops / Computers': 2.5,
      'Tablets': 0.5,
      'Televisions': 10,
      'Refrigerators / Washing machines': 45,
      'Chargers / Earphones / Cables': 0.2,
      'Batteries / Power banks': 0.3,
      'Other electronic appliances': 2,
    },
  };

  const BEHAVIOUR = { // ASSUMPTIONS mapping survey answers to behaviour (same defaults as the PoC model)
    roadFactor: 1.3,
    pWillingness: { 'Definitely yes': 0.8, 'Probably yes': 0.5, 'Not sure': 0.25, 'Probably not': 0.1, 'Definitely not': 0 },
    liftPerMotivator: 0.25,
    barrierLift: 0.5,
    maxP: 0.95,
    doorstepPrefMaxKm: 0.5,
    unknownDistanceKm: 1,
    notSureDevices: [1, 2],
    patienceDays: 3,
    nearbyKm: 1,
  };

  const DEFAULT_LEVERS = {
    doorstep: true, vans: 2,
    cash: false, dataDeletion: false, exchange: false, awareness: false,
  };

  // ------------------------------------------------------------------ utilities
  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const gauss = rng => Math.sqrt(-2 * Math.log(Math.max(rng(), 1e-12))) * Math.cos(2 * Math.PI * rng());
  const randInt = (rng, lo, hi) => lo + Math.floor(rng() * (hi - lo + 1));

  function makeProjection(lon0, lat0) {
    const kx = 111.320 * Math.cos(lat0 * Math.PI / 180), ky = 110.574;
    return {
      lon0, lat0,
      toXY: (lon, lat) => [(lon - lon0) * kx, (lat - lat0) * ky],
      toLL: (x, y) => [lon0 + x / kx, lat0 + y / ky],
      km: (a, b) => Math.hypot((a[0] - b[0]) * kx, (a[1] - b[1]) * ky),
    };
  }

  class Heap { // min-heap on .t, FIFO among equal times
    constructor() { this.a = []; this.seq = 0; }
    get size() { return this.a.length; }
    push(e) { e._s = this.seq++; const a = this.a; a.push(e); let i = a.length - 1;
      while (i > 0) { const p = (i - 1) >> 1; if (this.less(a[i], a[p])) { [a[i], a[p]] = [a[p], a[i]]; i = p; } else break; } }
    peek() { return this.a[0]; }
    pop() { const a = this.a, top = a[0], last = a.pop();
      if (a.length) { a[0] = last; let i = 0;
        for (;;) { const l = 2 * i + 1, r = l + 1; let m = i;
          if (l < a.length && this.less(a[l], a[m])) m = l;
          if (r < a.length && this.less(a[r], a[m])) m = r;
          if (m === i) break; [a[i], a[m]] = [a[m], a[i]]; i = m; } }
      return top; }
    less(x, y) { return x.t < y.t || (x.t === y.t && x._s < y._s); }
  }

  // ------------------------------------------------------------------ survey answer parsing
  const nums = s => (String(s).match(/\d+(\.\d+)?/g) || []).map(Number);
  function devicesCount(answer, rng, B) {
    if (!answer || /none/i.test(answer)) return 0;
    if (/not sure/i.test(answer)) return randInt(rng, B.notSureDevices[0], B.notSureDevices[1]);
    const n = nums(answer);
    if (n.length >= 2) return randInt(rng, n[0], n[1]);
    if (n.length === 1) return n[0];
    return randInt(rng, B.notSureDevices[0], B.notSureDevices[1]);
  }
  function maxTravelKm(answer, B) {
    if (!answer) return B.unknownDistanceKm;
    if (/doorstep/i.test(answer)) return B.doorstepPrefMaxKm;
    const n = nums(answer);
    if (!n.length) return B.unknownDistanceKm;
    const top = Math.max.apply(null, n);
    return /more|above|beyond|\+/i.test(answer) ? top * 1.5 : top;
  }

  const MOTIVATORS = {
    'Instant cash / UPI payment': (L) => L.cash,
    'Free doorstep collection': (L) => L.doorstep,
    'Secure personal data deletion': (L) => L.dataDeletion,
    'Exchange offers or shopping discounts': (L) => L.exchange,
    'Environmental protection': (L) => L.awareness,
    'Nearby collection centres': (L, h, B) => h.nearestKm <= B.nearbyKm,
  };
  const BARRIERS = {
    'I am concerned about personal data': (L) => L.dataDeletion,
    'I do not know where to recycle them': (L) => L.awareness,
    'They still have resale value': (L) => L.cash || L.exchange,
    'Collection centres are too far away': (L, h, B) => L.doorstep || h.nearestKm <= B.nearbyKm,
  };

  // ------------------------------------------------------------------ household generation
  /**
   * anchors: [{lon, lat, weight, pin}] — geocoded PIN-code centroids (weight = survey responses from that PIN)
   */
  function generateHouseholds(anchors, respondents, opts) {
    const S = Object.assign({}, SYNTHETIC, opts && opts.synthetic);
    const B = Object.assign({}, BEHAVIOUR, opts && opts.behaviour);
    const rng = mulberry32((opts && opts.seed) || 1);
    const n = (opts && opts.households) || S.householdsTotal;
    const totalW = anchors.reduce((a, x) => a + x.weight, 0);
    const proj = makeProjection(
      anchors.reduce((a, x) => a + x.lon * x.weight, 0) / totalW,
      anchors.reduce((a, x) => a + x.lat * x.weight, 0) / totalW);
    // Real building footprints (optional): per anchor, cumulative weights over nearby buildings.
    const B0 = opts && opts.buildings;
    let samplers = null;
    if (B0 && B0.lon && B0.lon.length) {
      const sig = S.householdSpreadKm;
      samplers = anchors.map(a => {
        const [ax, ay] = proj.toXY(a.lon, a.lat);
        const idx = [], cum = [];
        let total = 0;
        for (let j = 0; j < B0.lon.length; j++) {
          const [bx, by] = proj.toXY(B0.lon[j], B0.lat[j]);
          const d2 = (bx - ax) ** 2 + (by - ay) ** 2;
          if (d2 > 9 * sig * sig) continue;
          const w = Math.min(S.buildingWeightMaxM2, Math.max(S.buildingWeightMinM2, B0.area[j])) * Math.exp(-d2 / (2 * sig * sig));
          total += w; idx.push(j); cum.push(total);
        }
        return { idx, cum, total };
      });
    }
    const pickBuilding = k => {
      const sm = samplers[k];
      if (!sm || !sm.idx.length) return -1;
      const r = rng() * sm.total;
      let lo = 0, hi = sm.cum.length - 1;
      while (lo < hi) { const mid = (lo + hi) >> 1; if (sm.cum[mid] < r) lo = mid + 1; else hi = mid; }
      return sm.idx[lo];
    };
    const out = [];
    for (let i = 0; i < n; i++) {
      let r = rng() * totalW, k = 0;
      while (k < anchors.length - 1 && (r -= anchors[k].weight) > 0) k++;
      const a = anchors[k];
      let lon, lat, buildingIdx = -1;
      if (samplers) buildingIdx = pickBuilding(k);
      if (buildingIdx >= 0) {   // on a real building, with a few metres of jitter so co-located households stay visible
        const [bx, by] = proj.toXY(B0.lon[buildingIdx], B0.lat[buildingIdx]);
        [lon, lat] = proj.toLL(bx + (rng() - 0.5) * 0.008, by + (rng() - 0.5) * 0.008);
      } else {
        const [ax, ay] = proj.toXY(a.lon, a.lat);
        [lon, lat] = proj.toLL(ax + gauss(rng) * S.householdSpreadKm, ay + gauss(rng) * S.householdSpreadKm);
      }
      const rec = respondents[Math.floor(rng() * respondents.length)];
      const count = devicesCount(rec.stored, rng, B);
      const owned = (rec.owned && rec.owned.length) ? rec.owned : ['Other electronic appliances'];
      const devices = Array.from({ length: count }, () => owned[Math.floor(rng() * owned.length)]);
      out.push({
        id: i, lon, lat, anchorPin: a.pin, respondentId: rec.id, rec, devices, buildingIdx,
        placement: buildingIdx >= 0 ? 'building' : 'scatter',
        kg: devices.reduce((s, d) => s + (S.deviceKg[d] != null ? S.deviceKg[d] : 2), 0),
        maxKm: maxTravelKm(rec.distance, B),
        prefersDoorstep: /doorstep/i.test(rec.channel || '') || /doorstep/i.test(rec.distance || ''),
      });
    }
    return { households: out, projection: { lon0: proj.lon0, lat0: proj.lat0 } };
  }

  // k-means++ over households that store devices; returns [{lon, lat}]
  function optimiseSites(households, k, seed) {
    const pts = households.filter(h => h.devices.length);
    if (!pts.length || k <= 0) return [];
    const rng = mulberry32(seed || 7);
    const proj = makeProjection(pts[0].lon, pts[0].lat);
    const xy = pts.map(h => proj.toXY(h.lon, h.lat));
    const cs = [xy[Math.floor(rng() * xy.length)].slice()];
    while (cs.length < k) {
      const d2 = xy.map(p => Math.min.apply(null, cs.map(c => (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2)));
      let r = rng() * d2.reduce((a, b) => a + b, 0), j = 0;
      while (j < xy.length - 1 && (r -= d2[j]) > 0) j++;
      cs.push(xy[j].slice());
    }
    for (let it = 0; it < 40; it++) {
      const s = cs.map(() => [0, 0, 0]);
      for (const p of xy) {
        let b = 0, bd = Infinity;
        cs.forEach((c, j) => { const d = (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2; if (d < bd) { bd = d; b = j; } });
        s[b][0] += p[0]; s[b][1] += p[1]; s[b][2]++;
      }
      cs.forEach((c, j) => { if (s[j][2]) { c[0] = s[j][0] / s[j][2]; c[1] = s[j][1] / s[j][2]; } });
    }
    return cs.map(c => { const [lon, lat] = proj.toLL(c[0], c[1]); return { lon, lat }; });
  }

  // Straight-line router (fallback / tests): returns road-km estimate via road factor.
  function straightRouter(roadFactor) {
    return function (coords) {
      const proj = makeProjection(coords[0][0], coords[0][1]);
      const legsKm = [];
      for (let i = 1; i < coords.length; i++) legsKm.push(proj.km(coords[i - 1], coords[i]) * roadFactor);
      return { path: coords.slice(), legsKm, source: 'straight-line' };
    };
  }

  // ------------------------------------------------------------------ engine
  class Engine {
    /**
     * @param {object} o
     *   households  output of generateHouseholds().households
     *   projection  {lon0, lat0}
     *   centres     [{id, lon, lat}]
     *   depot       {lon, lat}
     *   levers      partial DEFAULT_LEVERS
     *   router      function(coords[[lon,lat]...]) -> {path, legsKm, source} | Promise thereof
     *   seed, synthetic, behaviour  (overrides)
     */
    constructor(o) {
      this.S = Object.assign({}, SYNTHETIC, o.synthetic);
      this.B = Object.assign({}, BEHAVIOUR, o.behaviour);
      this.L = Object.assign({}, DEFAULT_LEVERS, o.levers);
      this.proj = makeProjection(o.projection.lon0, o.projection.lat0);
      this.router = o.router || straightRouter(this.B.roadFactor);
      this.rng = mulberry32(o.seed || 42);
      this.seed = o.seed || 42;
      this.hh = o.households.map(h => Object.assign({}, h, { state: h.devices.length ? 'idle' : 'none', token: 0,
        rng: mulberry32(((this.seed * 2654435761) ^ ((h.id + 1) * 40503)) >>> 0) }));
      this.onExternal = o.onExternal || null;   // callback(h, status, info) for real bookings
      this.centres = (o.centres || []).map((c, i) => ({ id: c.id || i + 1, lon: c.lon, lat: c.lat, devices: 0, kg: 0, visits: 0 }));
      this.depot = Object.assign({}, o.depot);
      this.now = 0;
      this.heap = new Heap();
      this.queue = [];                 // doorstep requests waiting for a van (household refs)
      this.vans = [];
      this.trips = [];                 // active van trips
      this.dropTrips = [];             // households travelling to a centre
      this.blocked = false;            // waiting for an async route
      this.version = 0;                // bumps when any household state changes
      this.log = [];
      this.series = { t: [], doorDevices: [], dropDevices: [], queue: [], unmet: [] };
      this.k = { doorDevices: 0, dropDevices: 0, doorKg: 0, dropKg: 0, requests: 0, served: 0, cancelled: 0,
        blocked: 0, vanKm: 0, consumerKm: 0, waitMinSum: 0, waitN: 0, vanBusyMin: 0, trips: 0, routeSource: '',
        realBookings: 0, realCollected: 0, realCancelled: 0 };
      this.setVans(this.L.vans);
      this.refreshNearest();
      for (const h of this.hh) if (h.state === 'idle') this.scheduleDecision(h);
      this.heap.push({ t: 0, type: 'tick' });
      this.heap.push({ t: 60, type: 'sample' });
      this.emit('info', `Twin started: ${this.hh.length.toLocaleString()} households, ${this.centres.length} centres, ${this.vans.length} vans`);
    }

    // ---------------------------------------------------------------- configuration (live)
    setVans(n) {
      while (this.vans.length < n) this.vans.push({ id: this.vans.length + 1, state: 'idle', trip: null, km: 0, active: true });
      this.vans.forEach((v, i) => { v.active = i < n; });
      this.L.vans = n;
    }
    setLevers(partial) {
      const prevDoor = this.L.doorstep;
      Object.assign(this.L, partial);
      if (partial.vans != null) this.setVans(partial.vans);
      if (!this.L.doorstep && prevDoor) {
        // service withdrawn: waiting requests become unmet demand
        for (const h of this.queue) this.setState(h, 'blocked');
        this.k.blocked += this.queue.length; this.queue = [];
      }
      this.rescheduleAll();
      this.emit('lever', 'Scenario changed: ' + this.describeLevers());
    }
    setCentres(list) {
      const old = new Map(this.centres.map(c => [c.id, c]));
      this.centres = list.map((c, i) => Object.assign({ devices: 0, kg: 0, visits: 0 }, old.get(c.id) || {}, { id: c.id || i + 1, lon: c.lon, lat: c.lat }));
      this.refreshNearest();
      this.rescheduleAll();
      this.emit('network', `Network updated: ${this.centres.length} drop-off centre(s)`);
    }
    setDepot(d) { this.depot = { lon: d.lon, lat: d.lat }; }
    describeLevers() {
      const on = [['doorstep', `doorstep (${this.L.vans} van${this.L.vans > 1 ? 's' : ''})`], ['cash', 'cash/UPI'], ['dataDeletion', 'data deletion'],
        ['exchange', 'exchange offers'], ['awareness', 'awareness campaign']].filter(([k]) => this.L[k]).map(([, l]) => l);
      return on.length ? on.join(', ') : 'no doorstep, no incentives';
    }

    refreshNearest() {
      for (const h of this.hh) {
        h.nearestKm = Infinity; h.centreId = null;
        for (const c of this.centres) {
          const d = this.proj.km([h.lon, h.lat], [c.lon, c.lat]) * this.B.roadFactor;
          if (d < h.nearestKm) { h.nearestKm = d; h.centreId = c.id; }
        }
      }
    }

    // ---------------------------------------------------------------- behaviour
    probability(h) {
      const B = this.B, L = this.L;
      const base = B.pWillingness[h.rec.willingness] != null ? B.pWillingness[h.rec.willingness] : B.pWillingness['Not sure'];
      const matched = (h.rec.motivators || []).filter(m => MOTIVATORS[m] && MOTIVATORS[m](L, h, B)).length;
      const fixed = BARRIERS[h.rec.barrier] ? BARRIERS[h.rec.barrier](L, h, B) : false;
      return Math.min(B.maxP, base * (1 + B.liftPerMotivator * matched + (fixed ? B.barrierLift : 0)));
    }
    // Exponential waiting time measured in "active" minutes (08:00–21:00), so P(decide within horizon) = p.
    scheduleDecision(h) {
      h.token++;
      const p = this.probability(h);
      h.p = p;
      if (p <= 0) return;
      const activePerDay = this.S.activeEndMin - this.S.activeStartMin;
      const rate = -Math.log(1 - p) / (this.S.horizonDays * activePerDay);
      const wait = -Math.log(Math.max(h.rng(), 1e-12)) / rate;
      this.heap.push({ t: this.addActiveMinutes(this.now, wait), type: 'decide', h, token: h.token });
    }
    addActiveMinutes(t, add) {
      const S = this.S, day = 1440;
      let d = Math.floor(t / day), m = t - d * day;
      if (m < S.activeStartMin) m = S.activeStartMin;
      if (m >= S.activeEndMin) { d++; m = S.activeStartMin; }
      let left = add;
      while (left > S.activeEndMin - m) { left -= S.activeEndMin - m; d++; m = S.activeStartMin; if (d > 100000) break; }
      return d * day + m + left;
    }
    rescheduleAll() {
      for (const h of this.hh) {
        if (h.state === 'idle') this.scheduleDecision(h);
        else if (h.state === 'blocked' && this.channelFor(h)) {   // network change unlocks latent demand
          this.setState(h, 'idle'); this.k.blocked--;
          h.token++;
          this.heap.push({ t: this.addActiveMinutes(this.now, h.rng() * 600), type: 'decide', h, token: h.token, unlocked: true });
        }
      }
    }
    channelFor(h) {
      const canDrop = h.nearestKm <= h.maxKm;
      if (this.L.doorstep && (h.prefersDoorstep || !canDrop)) return 'doorstep';
      if (canDrop) return 'dropoff';
      return null;
    }
    setState(h, s) { if (h.state !== s) { h.state = s; this.version++; } }

    // ---------------------------------------------------------------- event processing
    advance(toMin) {
      while (!this.blocked && this.heap.size && this.heap.peek().t <= toMin) {
        const e = this.heap.pop();
        this.now = e.t;
        this.handle(e);
      }
      if (!this.blocked) this.now = Math.max(this.now, toMin);
    }

    handle(e) {
      switch (e.type) {
        case 'decide': return this.onDecide(e);
        case 'arrive': return this.onArrive(e);
        case 'pickup': return this.onPickup(e);
        case 'tripEnd': return this.onTripEnd(e);
        case 'tick': return this.onTick(e);
        case 'sample': return this.onSample(e);
      }
    }

    onDecide(e) {
      const h = e.h;
      if (e.token !== h.token || h.state !== 'idle') return;
      const ch = this.channelFor(h);
      this.k.requests++;
      if (!ch) {
        this.setState(h, 'blocked'); this.k.blocked++;
        if (this.k.blocked <= 3 || this.k.blocked % 50 === 0) this.emit('unmet', `Household #${h.id} wants to recycle but no channel is within reach (${this.k.blocked} so far)`, h);
        return;
      }
      if (ch === 'doorstep') {
        h.requestedAt = this.now; this.setState(h, 'queued'); this.queue.push(h);
        this.emit('request', `Doorstep request · household #${h.id} · ${h.devices.length} device(s)${e.unlocked ? ' (newly reachable)' : ''}`, h);
      } else {
        const c = this.centres.find(x => x.id === h.centreId);
        let arrive = this.now + (h.nearestKm / this.S.consumerSpeedKmh) * 60;
        arrive = this.nextOpen(arrive, h.rng);
        h.trip = { from: [h.lon, h.lat], to: [c.lon, c.lat], t0: this.now, t1: arrive, travelMin: (h.nearestKm / this.S.consumerSpeedKmh) * 60, centreId: c.id };
        this.setState(h, 'travelling'); this.dropTrips.push(h);
        this.k.consumerKm += 2 * h.nearestKm;
        this.heap.push({ t: arrive, type: 'arrive', h, token: h.token });
      }
    }
    nextOpen(t, rng) {
      const S = this.S, d = Math.floor(t / 1440), m = t - d * 1440;
      if (m < S.centreOpenMin) return d * 1440 + S.centreOpenMin + rng() * 60;
      if (m >= S.centreCloseMin) return (d + 1) * 1440 + S.centreOpenMin + rng() * 60;
      return t;
    }
    onArrive(e) {
      const h = e.h;
      if (h.state !== 'travelling') return;
      const c = this.centres.find(x => x.id === h.trip.centreId) || this.centres[0];
      this.dropTrips = this.dropTrips.filter(x => x !== h);
      this.setState(h, 'collected-drop');
      this.k.dropDevices += h.devices.length; this.k.dropKg += h.kg;
      if (c) { c.devices += h.devices.length; c.kg += h.kg; c.visits++; }
      this.emit('dropoff', `Drop-off at centre ${c ? c.id : '?'} · household #${h.id} · ${h.devices.length} device(s)`, h);
    }

    onTick() {
      const S = this.S, B = this.B;
      // cancellations
      const limit = B.patienceDays * 1440;
      const keep = [];
      for (const h of this.queue) {
        if (!h.real && this.now - h.requestedAt > limit) {
          this.setState(h, 'cancelled'); this.k.cancelled++;
          this.emit('cancel', `Request cancelled after ${B.patienceDays} days waiting · household #${h.id}`, h);
        } else keep.push(h);
      }
      this.queue = keep;
      // dispatch idle vans
      const m = this.now % 1440;
      const hasReal = this.queue.some(h => h.real);
      if ((this.L.doorstep || hasReal) && m >= S.shiftStartMin && m < S.shiftEndMin) {
        for (const v of this.vans) {
          if (!v.active || v.state !== 'idle' || !this.queue.length) continue;
          if (!this.dispatch(v)) break;
          if (this.blocked) break;
        }
      }
      this.heap.push({ t: this.now + S.tickMin, type: 'tick' });
    }

    planStops() {
      const S = this.S, q = this.queue.slice().sort((a, b) => (b.real ? 1 : 0) - (a.real ? 1 : 0) || a.requestedAt - b.requestedAt);
      const picked = [q.shift()];
      let devices = picked[0].devices.length;
      while (picked.length < S.maxStopsPerTrip && q.length) {
        const last = picked[picked.length - 1];
        let bi = -1, bd = Infinity;
        q.forEach((h, i) => { const d = this.proj.km([last.lon, last.lat], [h.lon, h.lat]); if (d < bd) { bd = d; bi = i; } });
        if (devices + q[bi].devices.length > S.vanCapacityDevices) break;
        devices += q[bi].devices.length; picked.push(q.splice(bi, 1)[0]);
      }
      // nearest-neighbour order from depot
      const order = [], left = picked.slice();
      let cur = [this.depot.lon, this.depot.lat];
      while (left.length) {
        let bi = 0, bd = Infinity;
        left.forEach((h, i) => { const d = this.proj.km(cur, [h.lon, h.lat]); if (d < bd) { bd = d; bi = i; } });
        const h = left.splice(bi, 1)[0]; order.push(h); cur = [h.lon, h.lat];
      }
      // trim so the trip ends before shift end (straight-line estimate)
      const fits = stops => {
        const pts = [[this.depot.lon, this.depot.lat]].concat(stops.map(h => [h.lon, h.lat]), [[this.depot.lon, this.depot.lat]]);
        let km = 0; for (let i = 1; i < pts.length; i++) km += this.proj.km(pts[i - 1], pts[i]) * this.B.roadFactor;
        const dur = km / S.vanSpeedKmh * 60 + stops.length * S.serviceMinPerStop;
        return (this.now % 1440) + dur <= S.shiftEndMin + 30;
      };
      while (order.length && !fits(order)) order.pop();
      return order;
    }

    dispatch(v) {
      const stops = this.planStops();
      if (!stops.length) return false;
      this.queue = this.queue.filter(h => !stops.includes(h));
      stops.forEach(h => this.setState(h, 'assigned'));
      v.state = 'planning';
      const coords = [[this.depot.lon, this.depot.lat]].concat(stops.map(h => [h.lon, h.lat]), [[this.depot.lon, this.depot.lat]]);
      const startAt = this.now;
      const res = this.router(coords);
      const start = r => this.startTrip(v, stops, r && r.legsKm && r.legsKm.length === coords.length - 1 ? r : straightRouter(this.B.roadFactor)(coords), startAt);
      if (res && typeof res.then === 'function') {
        this.blocked = true;
        res.then(r => r, () => null).then(r => {
          try { start(r); } catch (err) { start(null); }
          this.blocked = false;
        });
      } else start(res);
      return true;
    }

    startTrip(v, stops, route, t0) {
      const S = this.S;
      // cumulative path distance (km) and the path distance at which each waypoint is reached
      const path = route.path, cum = [0];
      for (let i = 1; i < path.length; i++) cum.push(cum[i - 1] + this.proj.km(path[i - 1], path[i]));
      const totalRoad = route.legsKm.reduce((a, b) => a + b, 0) || 1e-9;
      const scale = cum[cum.length - 1] / totalRoad;
      const segs = []; // {t0, t1, d0, d1}  (d in path-km)
      let t = t0, roadSoFar = 0;
      route.legsKm.forEach((km, i) => {
        const d0 = roadSoFar * scale, d1 = (roadSoFar + km) * scale;
        const dt = km / S.vanSpeedKmh * 60;
        segs.push({ t0: t, t1: t + dt, d0, d1 }); t += dt; roadSoFar += km;
        if (i < stops.length) { // service at stop i
          if (stops[i].real && this.onExternal) this.onExternal(stops[i], 'assigned', { van: v.id, etaMin: t });
          segs.push({ t0: t, t1: t + S.serviceMinPerStop, d0: d1, d1 }); t += S.serviceMinPerStop;
          this.heap.push({ t, type: 'pickup', h: stops[i], v });
        }
      });
      const trip = { van: v, stops, path, cum, segs, t0, t1: t, km: totalRoad, source: route.source, done: 0 };
      v.state = 'driving'; v.trip = trip;
      this.trips.push(trip);
      this.k.vanKm += totalRoad; v.km += totalRoad; this.k.trips++;
      this.k.routeSource = route.source;
      this.heap.push({ t, type: 'tripEnd', v, trip });
      this.emit('dispatch', `Van ${v.id} dispatched · ${stops.length} stop(s) · ${totalRoad.toFixed(1)} km (${route.source})`);
    }

    onPickup(e) {
      const h = e.h;
      if (e.v.trip) e.v.trip.done++;
      if (h.state === 'collected-door' || h.state === 'cancelled') return;   // already confirmed by a real driver
      this.setState(h, 'collected-door');
      if (h.real) { this.k.realCollected++; if (this.onExternal) this.onExternal(h, 'collected', { van: e.v.id }); }
      h.waitMin = this.now - h.requestedAt;
      this.k.doorDevices += h.devices.length; this.k.doorKg += h.kg; this.k.served++;
      this.k.waitMinSum += h.waitMin; this.k.waitN++;
      this.emit('pickup', `Van ${e.v.id} collected ${h.devices.length} device(s) from household #${h.id} · waited ${(h.waitMin / 60).toFixed(1)} h`, h);
    }
    onTripEnd(e) {
      const v = e.v;
      this.k.vanBusyMin += e.trip.t1 - e.trip.t0;
      this.trips = this.trips.filter(x => x !== e.trip);
      v.state = 'idle'; v.trip = null;
      this.emit('return', `Van ${v.id} back at depot`);
    }
    onSample() {
      const s = this.series;
      s.t.push(this.now / 60);
      s.doorDevices.push(this.k.doorDevices); s.dropDevices.push(this.k.dropDevices);
      s.queue.push(this.queue.length); s.unmet.push(this.k.blocked + this.k.cancelled);
      this.heap.push({ t: this.now + 60, type: 'sample' });
    }

    emit(kind, text, h) {
      this.logSeq = (this.logSeq || 0) + 1;
      this.log.push({ seq: this.logSeq, t: this.now, kind, text, id: h ? h.id : null });
      if (this.log.length > 400) this.log.splice(0, this.log.length - 400);
    }

    // ---------------------------------------------------------------- real bookings (from the booking server)
    injectBooking(b) {
      if (this.hh.some(h => h.bookingId === b.id)) return null;
      const devices = [];
      for (const [type, n] of Object.entries(b.devices || {})) for (let i = 0; i < n; i++) devices.push(type);
      const id = this.hh.length;
      const h = {
        id, lon: b.lon, lat: b.lat, real: true, bookingId: b.id, anchorPin: 'booking', respondentId: null,
        rec: { willingness: 'Definitely yes', motivators: [], barrier: '', channel: 'Free doorstep pickup', distance: 'Prefer doorstep pickup', owned: [] },
        devices, kg: devices.reduce((s, d) => s + (this.S.deviceKg[d] != null ? this.S.deviceKg[d] : 2), 0),
        maxKm: 0, prefersDoorstep: true, state: 'queued', token: 0, requestedAt: this.now, p: 1,
        rng: mulberry32(id + 7919), placement: 'booking',
      };
      h.nearestKm = Infinity;
      this.hh.push(h); this.queue.push(h); this.version++; this.k.realBookings++;
      this.emit('real', `REAL booking ${b.id} - ${devices.length} device(s)${b.dataDeletion ? ' - data deletion requested' : ''}`, h);
      return h;
    }
    externalUpdate(bookingId, status, van) {
      const h = this.hh.find(x => x.bookingId === bookingId);
      if (!h || h.state === 'collected-door' || h.state === 'cancelled') return;
      if (status === 'driver-assigned') {   // a real driver claimed it: the simulated fleet stands down if it has not set off yet
        h.driverVan = van;
        if (h.state === 'queued') {
          this.queue = this.queue.filter(x => x !== h);
          this.setState(h, 'assigned');
          this.emit('real', `REAL booking ${bookingId} claimed by driver of van ${van}`, h);
        }
        return;
      }
      if (status === 'collected') {
        this.queue = this.queue.filter(x => x !== h);
        this.setState(h, 'collected-door'); h.waitMin = this.now - h.requestedAt;
        this.k.doorDevices += h.devices.length; this.k.doorKg += h.kg; this.k.served++; this.k.realCollected++;
        this.emit('pickup', `REAL booking ${bookingId} confirmed collected by driver`, h);
      } else if (status === 'cancelled') {
        this.queue = this.queue.filter(x => x !== h);
        this.setState(h, 'cancelled'); this.k.realCancelled++;
        this.emit('cancel', `REAL booking ${bookingId} cancelled`, h);
      }
    }
    // Run fn with a different router (e.g. straight lines while fast-forwarding)
    withRouter(router, fn) { const old = this.router; this.router = router; try { fn(); } finally { this.router = old; } }

    // ---------------------------------------------------------------- read-outs for views
    pointOnPath(trip, d) {
      const { path, cum } = trip;
      if (d <= 0) return path[0];
      for (let i = 1; i < cum.length; i++) {
        if (cum[i] >= d) {
          const f = (d - cum[i - 1]) / ((cum[i] - cum[i - 1]) || 1);
          return [path[i - 1][0] + (path[i][0] - path[i - 1][0]) * f, path[i - 1][1] + (path[i][1] - path[i - 1][1]) * f];
        }
      }
      return path[path.length - 1];
    }
    // Path-km travelled along a trip at time t
    distanceAt(trip, t) {
      const seg = trip.segs.find(s => t >= s.t0 && t <= s.t1) || (t < trip.t0 ? trip.segs[0] : trip.segs[trip.segs.length - 1]);
      const f = seg.t1 > seg.t0 ? Math.max(0, Math.min(1, (t - seg.t0) / (seg.t1 - seg.t0))) : 1;
      return seg.d0 + (seg.d1 - seg.d0) * f;
    }
    // Road-following trail for each van: the part of its route driven in the last windowMin minutes
    vanTrails(windowMin) {
      const out = [];
      for (const v of this.vans) {
        const tr = v.trip;
        if (!tr) continue;
        const d1 = this.distanceAt(tr, this.now), d0 = this.distanceAt(tr, Math.max(tr.t0, this.now - windowMin));
        if (d1 - d0 < 1e-4) continue;
        const coords = [this.pointOnPath(tr, d0)];
        for (let i = 0; i < tr.cum.length; i++) if (tr.cum[i] > d0 && tr.cum[i] < d1) coords.push(tr.path[i]);
        coords.push(this.pointOnPath(tr, d1));
        out.push({ id: v.id, coords });
      }
      return out;
    }
    vanPositions(t) {
      t = t == null ? this.now : t;
      return this.vans.filter(v => v.active || v.trip).map(v => {
        if (!v.trip) return { id: v.id, lon: this.depot.lon, lat: this.depot.lat, state: v.state, bearing: 0 };
        const seg = v.trip.segs.find(s => t >= s.t0 && t <= s.t1) || v.trip.segs[v.trip.segs.length - 1];
        const f = seg.t1 > seg.t0 ? (t - seg.t0) / (seg.t1 - seg.t0) : 1;
        const d = seg.d0 + (seg.d1 - seg.d0) * Math.max(0, Math.min(1, f));
        const p = this.pointOnPath(v.trip, d), q = this.pointOnPath(v.trip, d + 0.02);
        const bearing = Math.atan2(q[0] - p[0], q[1] - p[1]) * 180 / Math.PI;
        return { id: v.id, lon: p[0], lat: p[1], state: seg.d0 === seg.d1 ? 'collecting' : 'driving', bearing,
          stopsDone: v.trip.done, stops: v.trip.stops.length };
      });
    }
    dropPositions(t) {
      t = t == null ? this.now : t;
      return this.dropTrips.map(h => {
        const tr = h.trip, end = tr.t0 + tr.travelMin;
        const f = Math.max(0, Math.min(1, (t - tr.t0) / (tr.travelMin || 1)));
        const p = t >= end ? tr.to : [tr.from[0] + (tr.to[0] - tr.from[0]) * f, tr.from[1] + (tr.to[1] - tr.from[1]) * f];
        return { id: h.id, lon: p[0], lat: p[1], waiting: t >= end };
      });
    }
    kpis() {
      const k = this.k, withDev = this.hh.filter(h => h.devices.length).length;
      const collectedHH = this.hh.filter(h => h.state === 'collected-door' || h.state === 'collected-drop').length;
      const days = Math.max(this.now / 1440, 1e-9);
      const shiftMin = (this.S.shiftEndMin - this.S.shiftStartMin) * Math.ceil(days) * Math.max(1, this.L.vans);
      return {
        simDay: Math.floor(this.now / 1440) + 1,
        clock: this.now,
        devicesCollected: k.doorDevices + k.dropDevices,
        doorDevices: k.doorDevices, dropDevices: k.dropDevices,
        kgCollected: k.doorKg + k.dropKg,
        devicesStored: this.hh.reduce((a, h) => a + h.devices.length, 0),
        householdsWithDevices: withDev,
        participation: withDev ? collectedHH / withDev : 0,
        queue: this.queue.length,
        inTransit: this.dropTrips.length,
        unmet: k.blocked, cancelled: k.cancelled,
        meanWaitH: k.waitN ? k.waitMinSum / k.waitN / 60 : 0,
        vanKm: k.vanKm, consumerKm: k.consumerKm,
        kmPerDoorDevice: k.doorDevices ? k.vanKm / k.doorDevices : 0,
        vanUtilisation: this.L.doorstep ? Math.min(1, k.vanBusyMin / shiftMin) : 0,
        trips: k.trips, routeSource: k.routeSource,
        realBookings: k.realBookings, realCollected: k.realCollected, realCancelled: k.realCancelled,
        realPending: this.hh.filter(h => h.real && ['queued', 'assigned'].includes(h.state)).length,
      };
    }
  }

  const api = { Engine, generateHouseholds, optimiseSites, straightRouter, makeProjection, SYNTHETIC, BEHAVIOUR, DEFAULT_LEVERS, maxTravelKm, devicesCount, mulberry32 };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TwinEngine = api;
})(typeof window !== 'undefined' ? window : globalThis);
