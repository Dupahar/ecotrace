// Operations metrics for the startup report's unit economics, taken from the live Digital Twin engine.
// Same set-up as docs/compute_results.js (3,000 households on real Jammu buildings, 30 days, 3 k-means centres,
// doorstep pickup) but varying the number of vans and the stated-to-actual conversion assumption.
// Run from the project root:  node docs/startup/ops_metrics.js   -> docs/startup/ops.json
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.resolve(__dirname, '..', '..');
const ctx = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(root, 'poc/dashboard/data.js'), 'utf8'), ctx);
const D = ctx.window.ECOTRACE_DATA;
const T = require(path.join(root, 'twin/engine.js'));

const A = JSON.parse(fs.readFileSync(path.join(root, 'twin/data/anchors.json'), 'utf8'));
const BJ = JSON.parse(fs.readFileSync(path.join(root, 'twin/data/buildings.json'), 'utf8'));
const n = BJ.b.length / 4, B = { lon: new Float64Array(n), lat: new Float64Array(n), area: new Float32Array(n) };
for (let i = 0; i < n; i++) { B.lon[i] = BJ.b[4 * i] / 1e5; B.lat[i] = BJ.b[4 * i + 1] / 1e5; B.area[i] = BJ.b[4 * i + 2]; }

const HH = 3000, DAYS = 30, SEED = 42, REPS = 3;
const W = A.anchors.reduce((s, x) => s + x.weight, 0);
const depot = { lon: A.anchors.reduce((s, x) => s + x.lon * x.weight, 0) / W, lat: A.anchors.reduce((s, x) => s + x.lat * x.weight, 0) / W };

function run(vans, pScale) {
  const B0 = Object.assign({}, T.BEHAVIOUR);
  B0.pWillingness = {};
  for (const [k, v] of Object.entries(T.BEHAVIOUR.pWillingness)) B0.pWillingness[k] = Math.min(1, v * pScale);
  const gen = T.generateHouseholds(A.anchors, D.records, { seed: SEED, households: HH, buildings: B, behaviour: B0 });
  const centres = T.optimiseSites(gen.households, 3, SEED).map((c, i) => ({ id: i + 1, lon: c.lon, lat: c.lat }));
  const rs = [];
  for (let r = 0; r < REPS; r++) {
    const e = new T.Engine({ households: gen.households, projection: gen.projection, centres, depot,
      levers: { doorstep: true, vans }, seed: SEED + 101 * r, behaviour: B0 });
    e.advance(DAYS * 1440);
    const k = e.kpis();
    rs.push({ served: e.k.served, doorDevices: k.doorDevices, doorKg: e.k.doorKg, dropDevices: k.dropDevices,
      vanKm: k.vanKm, vanUtilisation: k.vanUtilisation, meanWaitH: k.meanWaitH, cancelled: k.cancelled, trips: k.trips,
      householdsWithDevices: k.householdsWithDevices, participation: k.participation });
  }
  const m = {};
  for (const key of Object.keys(rs[0])) m[key] = rs.reduce((a, x) => a + x[key], 0) / rs.length;
  m.pickupsPerVanDay = m.served / (vans * DAYS);
  m.devicesPerPickup = m.doorDevices / m.served;
  m.kgPerPickup = m.doorKg / m.served;
  m.kmPerPickup = m.vanKm / m.served;
  return { vans, pScale, ...m };
}

const out = { config: { households: HH, days: DAYS, seed: SEED, reps: REPS, centres: 3, doorstep: true,
  note: 'Device weights and all behaviour conversions are model ASSUMPTIONS (twin/engine.js); results are illustrative.' }, runs: [] };
for (const pScale of [0.5, 1.0, 1.5]) for (const vans of [1, 2, 3]) {
  const r = run(vans, pScale);
  out.runs.push(r);
  console.log(`conv x${pScale} vans ${vans}: pickups ${r.served.toFixed(0)} (${r.pickupsPerVanDay.toFixed(1)}/van-day), ` +
    `${r.devicesPerPickup.toFixed(2)} dev & ${r.kgPerPickup.toFixed(1)} kg per pickup, ${r.kmPerPickup.toFixed(2)} km/pickup, ` +
    `util ${(100 * r.vanUtilisation).toFixed(0)}%, wait ${r.meanWaitH.toFixed(1)} h, cancelled ${r.cancelled.toFixed(0)}`);
}
fs.writeFileSync(path.join(__dirname, 'ops.json'), JSON.stringify(out, null, 1));
