// Recomputes every figure quoted in the synopsis from source data and code, and writes docs/results.json.
// Run from the project root:  node docs/compute_results.js
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.resolve(__dirname, '..');
const ctx = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(root, 'poc/dashboard/data.js'), 'utf8'), ctx);
const D = ctx.window.ECOTRACE_DATA;
const Sim = require(path.join(root, 'poc/dashboard/sim.js'));
const T = require(path.join(root, 'twin/engine.js'));
const SA = require(path.join(root, 'twin/sensitivity.js'));

const out = { generated: new Date().toISOString(), survey: {}, poc: {}, twin: {} };

// ---- survey
out.survey.meta = D.meta;
out.survey.quality_flags = D.quality.length;
out.survey.quality_by_field = D.quality.reduce((o, q) => (o[q.field] = (o[q.field] || 0) + 1, o), {});
out.survey.summary = {};
for (const [k, s] of Object.entries(D.summary)) out.survey.summary[k] = { question: s.question, answered: s.answered, multi: s.multi, rows: s.rows };
out.survey.pins = D.pins;

// ---- PoC presets (same as dashboard "Add the 5 preset scenarios": 2,000 households, 90 days, 20 runs, seed 42)
const PRESETS = [
  ['A', 'Status quo: 3 centres', { centres: 3, doorstep: false }],
  ['B', '6 optimised centres', { centres: 6, placement: 'kmeans', doorstep: false }],
  ['C', '3 centres + doorstep (1 van, 10 pickups/day)', { centres: 3, doorstep: true, vans: 1, pickupsPerVanDay: 10 }],
  ['D', 'C + instant cash + certified data deletion', { centres: 3, doorstep: true, vans: 1, pickupsPerVanDay: 10, cash: true, dataDeletion: true }],
  ['E', 'D with 2 vans', { centres: 3, doorstep: true, vans: 2, pickupsPerVanDay: 10, cash: true, dataDeletion: true }],
];
out.poc.config = { households: 2000, horizonDays: 90, runs: 20, seed: 42 };
out.poc.scenarios = PRESETS.map(([id, name, p]) => {
  const r = Sim.simulate(p, D.records);
  const pick = k => ({ mean: r.stats[k].mean, p5: r.stats[k].p5, p95: r.stats[k].p95 });
  return { id, name, devicesCollected: pick('devicesCollected'), participationRate: pick('participationRate'),
    meanWaitDays: pick('meanWaitDays'), cancelled: pick('cancelled') };
});

// ---- Live twin: buildings, anchors, sensitivity (same defaults as the twin UI)
const A = JSON.parse(fs.readFileSync(path.join(root, 'twin/data/anchors.json'), 'utf8'));
const BJ = JSON.parse(fs.readFileSync(path.join(root, 'twin/data/buildings.json'), 'utf8'));
const n = BJ.b.length / 4, B = { lon: new Float64Array(n), lat: new Float64Array(n), area: new Float32Array(n) };
for (let i = 0; i < n; i++) { B.lon[i] = BJ.b[4 * i] / 1e5; B.lat[i] = BJ.b[4 * i + 1] / 1e5; B.area[i] = BJ.b[4 * i + 2]; }
out.twin.anchors = A.anchors.map(a => ({ pin: a.pin, weight: a.weight, label: a.label.split(',').slice(0, 2).join(','), lat: a.lat, lon: a.lon }));
out.twin.excluded = A.excluded;
out.twin.buildings = BJ.meta;
const gen = T.generateHouseholds(A.anchors, D.records, { seed: 42, households: 3000, buildings: B });
out.twin.households = gen.households.length;
out.twin.householdsOnBuildings = gen.households.filter(h => h.placement === 'building').length;
const sites = T.optimiseSites(gen.households, 3, 42).map((c, i) => ({ id: i + 1, lon: c.lon, lat: c.lat }));
const W = A.anchors.reduce((s, x) => s + x.weight, 0);
const depot = { lon: A.anchors.reduce((s, x) => s + x.lon * x.weight, 0) / W, lat: A.anchors.reduce((s, x) => s + x.lat * x.weight, 0) / W };
const cfg = { anchors: A.anchors, respondents: D.records, buildings: B, households: 3000, seed: 42, centres: sites, depot,
  levers: { doorstep: true, vans: 2 }, days: 30, reps: 3, bootstrap: 20 };
const res = SA.run(cfg);
out.twin.sensitivity = { config: { households: 3000, days: 30, reps: 3, bootstrap: 20, centres: 3, vans: 2, doorstep: true, seed: 42 },
  base: res.base, rows: res.rows.map(r => ({ label: r.label, low: r.low, high: r.high, lowRes: r.lowRes, highRes: r.highRes })),
  bootstrap: (() => { const o = {}; for (const m of Object.keys(res.base)) { const v = res.boot.map(b => b[m]).sort((a, b) => a - b);
    const q = p => v[Math.min(v.length - 1, Math.round(p * (v.length - 1)))]; o[m] = { p5: q(0.05), p50: q(0.5), p95: q(0.95) }; } return o; })() };
fs.writeFileSync(path.join(__dirname, 'results.json'), JSON.stringify(out, null, 1));
console.log('PoC:', out.poc.scenarios.map(s => `${s.id} ${Math.round(s.devicesCollected.mean)}`).join(' | '));
console.log('Twin base devices:', Math.round(res.base.devicesCollected), 'bootstrap P5-P95:', Math.round(out.twin.sensitivity.bootstrap.devicesCollected.p5), '-', Math.round(out.twin.sensitivity.bootstrap.devicesCollected.p95));
console.log('Households on buildings:', out.twin.householdsOnBuildings, '/', out.twin.households);
