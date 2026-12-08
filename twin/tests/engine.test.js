// Run from twin/:  node --test tests/engine.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');

global.window = {};
require(path.join(__dirname, '..', '..', 'poc', 'dashboard', 'data.js'));
const T = require(path.join(__dirname, '..', 'engine.js'));
const R = window.ECOTRACE_DATA.records;

// Arbitrary test coordinates (not real places).
const ANCHORS = [{ lon: 0, lat: 0, weight: 4, pin: 'A' }, { lon: 0.03, lat: 0.02, weight: 2, pin: 'B' }];
const gen = T.generateHouseholds(ANCHORS, R, { seed: 3, households: 1200 });
const sites = T.optimiseSites(gen.households, 3, 5).map((c, i) => ({ id: i + 1, lon: c.lon, lat: c.lat }));
const make = (levers, extra) => new T.Engine(Object.assign({ households: gen.households, projection: gen.projection, centres: sites,
  depot: { lon: 0.01, lat: 0.01 }, levers, seed: 9 }, extra));

const collected = e => e.hh.filter(h => h.state === 'collected-door' || h.state === 'collected-drop');

test('households inherit survey answers', () => {
  const ids = new Set(R.map(r => r.id));
  assert.ok(gen.households.every(h => ids.has(h.respondentId)));
  assert.ok(gen.households.every(h => h.devices.every(d => h.rec.owned.includes(d) || d === 'Other electronic appliances')));
});

test('deterministic for a fixed seed', () => {
  const a = make({ doorstep: true }), b = make({ doorstep: true });
  a.advance(5 * 1440); b.advance(5 * 1440);
  assert.deepEqual(a.kpis(), b.kpis());
});

test('device conservation and KPI consistency', () => {
  const e = make({ doorstep: true, vans: 2, cash: true });
  e.advance(20 * 1440);
  const k = e.kpis();
  const sum = collected(e).reduce((a, h) => a + h.devices.length, 0);
  assert.equal(sum, k.devicesCollected);
  assert.equal(k.doorDevices + k.dropDevices, k.devicesCollected);
  assert.ok(k.devicesCollected <= k.devicesStored);
  const last = e.series.doorDevices.length - 1;
  assert.ok(e.series.doorDevices[last] <= k.doorDevices);
});

test('decisions only happen during active hours; pickups only during/near shift', () => {
  const e = make({ doorstep: true, vans: 3 });
  e.advance(10 * 1440);
  const S = T.SYNTHETIC;
  for (const ev of e.log.filter(x => x.kind === 'request')) {
    const m = ev.t % 1440;
    assert.ok(m >= S.activeStartMin && m <= S.activeEndMin, `request at minute ${m}`);
  }
  for (const ev of e.log.filter(x => x.kind === 'dispatch')) {
    const m = ev.t % 1440;
    assert.ok(m >= S.shiftStartMin && m < S.shiftEndMin, `dispatch at minute ${m}`);
  }
});

test('more vans => shorter waits (same seed)', () => {
  const one = make({ doorstep: true, vans: 1, cash: true, dataDeletion: true }); one.advance(15 * 1440);
  const four = make({ doorstep: true, vans: 4, cash: true, dataDeletion: true }); four.advance(15 * 1440);
  assert.ok(four.kpis().meanWaitH <= one.kpis().meanWaitH);
  assert.ok(four.kpis().cancelled <= one.kpis().cancelled);
});

test('no channels => no collection, all demand unmet', () => {
  const e = make({ doorstep: false }, { centres: [] });
  e.advance(10 * 1440);
  assert.equal(e.kpis().devicesCollected, 0);
  assert.ok(e.kpis().unmet > 0);
});

test('adding a centre live unlocks blocked households', () => {
  const e = make({ doorstep: false }, { centres: [] });
  e.advance(5 * 1440);
  const blockedBefore = e.kpis().unmet;
  const blockedIds = e.hh.filter(h => h.state === 'blocked').map(h => h.id);
  e.setCentres(sites);
  assert.ok(e.kpis().unmet < blockedBefore, 'blocked households within reach of a new centre are released immediately');
  e.advance(10 * 1440);
  const nowCollected = blockedIds.filter(id => e.hh[id].state === 'collected-drop').length;
  assert.ok(nowCollected > 0, 'previously blocked households end up dropping off');
});

test('async router blocks the clock until the route arrives', async () => {
  let resolveRoute;
  const router = coords => new Promise(r => { resolveRoute = () => r(T.straightRouter(1.3)(coords)); });
  const e = make({ doorstep: true, vans: 1 }, { router });
  e.advance(3 * 1440);
  assert.equal(e.blocked, true);
  const frozen = e.now;
  e.advance(e.now + 500);
  assert.equal(e.now, frozen, 'clock must not move while blocked');
  resolveRoute();
  await new Promise(r => setTimeout(r, 0));
  assert.equal(e.blocked, false);
  assert.equal(e.trips.length, 1);
});

test('van position stays on its path and ends at depot', () => {
  const e = make({ doorstep: true, vans: 1 });
  let trip = null;
  while (!trip && e.now < 5 * 1440) { e.advance(e.now + 15); trip = e.trips[0]; }
  assert.ok(trip, 'a trip should start');
  const p0 = e.vanPositions(trip.t0)[0], p1 = e.vanPositions(trip.t1)[0];
  assert.ok(Math.abs(p0.lon - e.depot.lon) < 1e-6 && Math.abs(p0.lat - e.depot.lat) < 1e-6);
  assert.ok(Math.abs(p1.lon - e.depot.lon) < 1e-6 && Math.abs(p1.lat - e.depot.lat) < 1e-6);
});

// ---------------------------------------------------------------- v2 features
test('households are placed on supplied buildings', () => {
  const B = { lon: new Float64Array([0.001, 0.002, 0.03]), lat: new Float64Array([0.001, -0.001, 0.02]), area: new Float32Array([100, 300, 200]) };
  const g = T.generateHouseholds(ANCHORS, R, { seed: 1, households: 300, buildings: B });
  assert.ok(g.households.every(h => h.placement === 'building' && h.buildingIdx >= 0));
  for (const h of g.households) {   // within ~10 m of its building centroid
    const dx = (h.lon - B.lon[h.buildingIdx]) * 111320, dy = (h.lat - B.lat[h.buildingIdx]) * 110574;
    assert.ok(Math.hypot(dx, dy) < 10);
  }
});

test('common random numbers: a lever change does not reshuffle unaffected households', () => {
  // Households with "No particular incentive"/"No particular reason" are unaffected by cash; their decision times must match.
  const a = make({ doorstep: true }), b = make({ doorstep: true, cash: true });
  a.advance(10 * 1440); b.advance(10 * 1440);
  const unaffected = a.hh.filter(h => h.devices.length && !(h.rec.motivators || []).includes('Instant cash / UPI payment')
    && h.rec.barrier !== 'They still have resale value');
  // compare per-household request times directly (the event log is a capped rolling window)
  const same = unaffected.every(h => a.hh[h.id].requestedAt === b.hh[h.id].requestedAt);
  assert.ok(unaffected.filter(h => a.hh[h.id].requestedAt != null).length > 20, 'enough unaffected households requested');
  assert.ok(same, 'unaffected households request at identical times in both scenarios');
});

test('real booking: injected, served first, reported via onExternal', () => {
  const calls = [];
  const e = make({ doorstep: true, vans: 1 }, { onExternal: (h, s, info) => calls.push([h.bookingId, s, info.van]) });
  e.advance(9 * 60 - 1);
  const h = e.injectBooking({ id: 'BTEST01', lon: 0.005, lat: 0.005, devices: { 'Mobile phones': 2 }, dataDeletion: true });
  assert.equal(h.state, 'queued');
  assert.equal(e.injectBooking({ id: 'BTEST01', lon: 0, lat: 0, devices: {} }), null, 'duplicate ignored');
  e.advance(2 * 1440);
  assert.equal(h.state, 'collected-door');
  assert.deepEqual(calls.map(c => c[1]), ['assigned', 'collected']);
  assert.equal(e.kpis().realCollected, 1);
});

test('driver claim removes a real booking from the simulated queue; driver confirmation collects it', () => {
  const e = make({ doorstep: true, vans: 1 });
  e.advance(60);   // before shift start, so it is still queued
  const h = e.injectBooking({ id: 'BTEST02', lon: 0.004, lat: 0.004, devices: { Tablets: 1 } });
  e.externalUpdate('BTEST02', 'driver-assigned', 5);
  assert.equal(h.state, 'assigned');
  assert.ok(!e.queue.includes(h));
  e.advance(2 * 1440);
  assert.equal(h.state, 'assigned', 'simulated fleet must not collect a driver-claimed booking');
  e.externalUpdate('BTEST02', 'collected');
  assert.equal(h.state, 'collected-door');
});

test('van trails follow the route geometry', () => {
  const e = make({ doorstep: true, vans: 1 });
  while (!e.trips.length && e.now < 5 * 1440) e.advance(e.now + 15);
  e.advance(e.now + 20);
  const tr = e.vanTrails(75);
  assert.ok(tr.length >= 1 && tr[0].coords.length >= 2);
  const trip = e.trips[0];
  // every trail vertex lies on the trip path (within numerical tolerance)
  for (const c of tr[0].coords) {
    const onPath = trip.path.some((p, i) => i > 0 && distToSeg(c, trip.path[i - 1], p) < 1e-7);
    assert.ok(onPath);
  }
});
function distToSeg(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy;
  const t = L ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L)) : 0;
  return Math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy));
}

test('sensitivity analysis runs and reports a bootstrap spread', () => {
  const SA = require(path.join(__dirname, '..', 'sensitivity.js'));
  const res = SA.run({ anchors: ANCHORS, respondents: R, households: 400, seed: 3, centres: sites, depot: { lon: 0.01, lat: 0.01 },
    levers: { doorstep: true, vans: 2 }, days: 10, reps: 1, bootstrap: 5 });
  assert.equal(res.rows.length, SA.PARAMS.length);
  const pScale = res.rows.find(r => r.key === 'pScale');
  assert.ok(pScale.highRes.devicesCollected > pScale.lowRes.devicesCollected, 'higher willingness -> more devices');
  assert.equal(res.boot.length, 5);
});
