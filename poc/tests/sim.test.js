// Run: node --test tests/sim.test.js   (from the poc/ folder)
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');

global.window = {};
require(path.join(__dirname, '..', 'dashboard', 'data.js'));
const Sim = require(path.join(__dirname, '..', 'dashboard', 'sim.js'));
const R = window.ECOTRACE_DATA.records;
const base = { households: 800, runs: 5, horizonDays: 60 };

test('survey data loaded', () => {
  assert.ok(R.length > 0);
  assert.equal(window.ECOTRACE_DATA.meta.n, R.length);
});

test('answer parsing', () => {
  const A = Sim.DEFAULTS.assumptions;
  assert.equal(Sim.maxTravelKm('Within 1 km', A), 1);
  assert.equal(Sim.maxTravelKm('1–3 km', A), 3);
  assert.equal(Sim.maxTravelKm('Prefer doorstep pickup', A), A.doorstepPrefMaxKm);
  assert.equal(Sim.maxTravelKm('', A), A.unknownDistanceKm);
  const rng = Sim.mulberry32(1);
  assert.equal(Sim.devicesFor('None', rng, A), 0);
  for (let i = 0; i < 50; i++) {
    const d = Sim.devicesFor('3–5', rng, A);
    assert.ok(d >= 3 && d <= 5);
  }
});

test('same seed gives identical results; different seed differs', () => {
  const a = Sim.simulate(base, R), b = Sim.simulate(base, R), c = Sim.simulate({ ...base, seed: 7 }, R);
  assert.deepEqual(a.stats, b.stats);
  assert.notDeepEqual(a.stats, c.stats);
});

test('conservation: every stored device is either collected or not', () => {
  const r = Sim.simulateOnce(Sim.mergeParams({ ...base, doorstep: true, cash: true }), R, 3);
  const collected = r.households.filter(h => h.outcome === 'doorstep' || h.outcome === 'dropoff').reduce((a, h) => a + h.devices, 0);
  assert.equal(collected, r.metrics.devicesCollected);
  const sumDaily = r.daily.doorstep.reduce((a, b) => a + b, 0) + r.daily.dropoff.reduce((a, b) => a + b, 0);
  assert.equal(sumDaily, r.metrics.devicesCollected);
  const outcomes = ['no-devices', 'no-access', 'declined', 'doorstep', 'dropoff', 'cancelled', 'backlog'];
  assert.ok(r.households.every(h => outcomes.includes(h.outcome)), 'every household has a final outcome');
});

test('doorstep capacity is never exceeded', () => {
  const P = Sim.mergeParams({ ...base, doorstep: true, vans: 1, pickupsPerVanDay: 3, cash: true, dataDeletion: true });
  const r = Sim.simulateOnce(P, R, 11);
  const perDay = new Array(P.horizonDays).fill(0);
  r.households.filter(h => h.outcome === 'doorstep').forEach(h => perDay[h.day + h.waitDays]++);
  assert.ok(Math.max(...perDay) <= 3);
  assert.ok(r.households.filter(h => h.outcome === 'doorstep').every(h => h.waitDays <= P.assumptions.patienceDays));
});

test('no channels means nothing is collected', () => {
  const r = Sim.simulate({ ...base, centres: 0, doorstep: false }, R);
  assert.equal(r.stats.devicesCollected.mean, 0);
});

test('levers move outcomes in the expected direction (same seed)', () => {
  const s0 = Sim.simulate({ ...base, doorstep: true }, R).stats;
  const s1 = Sim.simulate({ ...base, doorstep: true, cash: true, dataDeletion: true }, R).stats;
  assert.ok(s1.participationRate.mean >= s0.participationRate.mean, 'incentives should not reduce participation');
  const tight = Sim.simulate({ ...base, doorstep: true, vans: 1, pickupsPerVanDay: 2 }, R).stats;
  const loose = Sim.simulate({ ...base, doorstep: true, vans: 4, pickupsPerVanDay: 20 }, R).stats;
  assert.ok(tight.meanWaitDays.mean >= loose.meanWaitDays.mean, 'less capacity should not shorten waits');
});

test('nearest-neighbour tour of a unit square is its perimeter', () => {
  const km = Sim.tourKm({ x: 0, y: 0 }, [{ x: 1, y: 0 }, { x: 1, y: 1 }, { x: 0, y: 1 }]);
  assert.ok(Math.abs(km - 4) < 1e-9);
});
