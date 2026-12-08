<div align="center">

<img src="docs/assets/banner.svg" alt="EcoTrace: doorstep e-waste pickup for Jammu, with a live digital twin to plan it" width="100%"/>

<br/>

**Book a free doorstep e-waste pickup in a minute, track the van live, and get a signed record that your data was wiped,
while a survey-driven digital twin shows planners which changes actually get more gadgets out of drawers.**

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-C8F169?style=for-the-badge&labelColor=1E1B3A)](LICENSE)
![Python](https://img.shields.io/badge/Python_3-stdlib_only-1E1B3A?style=for-the-badge&logo=python&logoColor=FFD166)
![JavaScript](https://img.shields.io/badge/Vanilla_JS-no_build-1E1B3A?style=for-the-badge&logo=javascript&logoColor=F7DF1E)
![MapLibre](https://img.shields.io/badge/MapLibre-1E1B3A?style=for-the-badge&logo=maplibre&logoColor=B9E3FF)
![CesiumJS](https://img.shields.io/badge/CesiumJS-1E1B3A?style=for-the-badge&logo=cesium&logoColor=6CADDF)
![AWS](https://img.shields.io/badge/AWS-1E1B3A?style=for-the-badge&logo=amazonwebservices&logoColor=FF9900)

[Video](#-launch-video) ·
[How it works](#-how-it-works) ·
[Screenshots](#-screenshots) ·
[Results](#-what-the-twin-shows) ·
[Quick start](#-quick-start) ·
[Deploy](#%EF%B8%8F-deployed-on-aws) ·
[License](#-license)

</div>

---

## 🎬 Launch video

<div align="center">

<a href="https://dupahar.github.io/ecotrace/docs/launch-video/EcoTrace_Launch_Video.mp4">
  <img src="docs/assets/launch-teaser.gif" alt="EcoTrace launch video teaser" width="88%"/>
</a>

**[▶ Watch the full launch video](https://dupahar.github.io/ecotrace/docs/launch-video/EcoTrace_Launch_Video.mp4)** · 2 min 10 s · 1080p · [download](docs/launch-video/EcoTrace_Launch_Video.mp4)

</div>

<details>
<summary><b>🎞️ All 15 scenes at a glance</b></summary>
<br/>
<img src="docs/assets/storyboard.png" alt="Storyboard of the 15 scenes in the launch video" width="100%"/>
<br/>
<sub>The video is generated from code: <code>docs/launch-video/scenes/*.html</code> are rendered and captured by
<code>docs/launch-video/src/</code>.</sub>
</details>

## 💡 Why

In our Jammu household survey, **66% of households keep old electronics at home**, and only **5%** hand them to an
authorised recycler. People hold on to devices because of privacy worries, "I might need it", and the hassle of
getting to a collection centre.

EcoTrace tackles both halves of the problem:

<table>
<tr>
<td width="50%" valign="top">

### 🚐 Operate: the live service
- **Residents** drop a pin, count their items, pick a slot and tick *wipe my data*. No sign-up, no name, no phone number.
- **Dispatchers** see the booking land in the ops console and send a van with one click.
- **Drivers'** phones become the van tracker, then collect, weigh and record the data wipe at the door.
- **Everyone** gets a signed collection record that anyone can check at `/verify`.
- **Recyclers** receive batched hand-over manifests.

</td>
<td width="50%" valign="top">

### 🗺️ Plan: the digital twin
- **3,000 simulated households**, each a resample of a real survey respondent, placed on **263,572 real building footprints**.
- **Scenario levers**: centres, doorstep pickup, vans, instant cash, certified data deletion, awareness.
- **A | B comparison** on matched random draws, so differences come from the scenario rather than noise.
- **Sensitivity analysis**: a tornado chart over 10 assumptions plus a survey-sampling bootstrap.
- **Live link**: real bookings and van GPS stream straight into the twin.

</td>
</tr>
</table>

## 🔄 How it works

<div align="center">
  <img src="docs/assets/how-it-works.svg" alt="How EcoTrace works: survey, data pipeline, agent-based twin, A/B scenarios and sensitivity on the planning side; resident booking, ops console, driver app, signed record and recycler manifest on the operating side; a live link streams real bookings and van GPS into the twin" width="100%"/>
</div>

## 🖼️ Screenshots

<div align="center">
  <img src="docs/major_project/figures/shots/twin_map.png" alt="Digital twin map of Jammu with vans, households and live KPIs" width="100%"/>
  <br/><sub><b>The digital twin:</b> simulated households on real buildings, vans on real roads, and live KPIs.</sub>
</div>

<br/>

<table>
<tr>
<td width="25%" align="center"><img src="docs/major_project/figures/shots/ph_landing.png" alt="Landing page"/><br/><sub><b>Landing page</b></sub></td>
<td width="25%" align="center"><img src="docs/major_project/figures/shots/bk1_map.png" alt="Booking: drop a pin"/><br/><sub><b>Book:</b> drop a pin</sub></td>
<td width="25%" align="center"><img src="docs/major_project/figures/shots/trk_van_top.png" alt="Live van tracking"/><br/><sub><b>Track:</b> live van ETA</sub></td>
<td width="25%" align="center"><img src="docs/major_project/figures/shots/drv_stop.png" alt="Driver app"/><br/><sub><b>Driver app:</b> stops + GPS</sub></td>
</tr>
</table>

<table>
<tr>
<td width="50%"><img src="docs/major_project/figures/shots/ops_overview2.png" alt="Ops console overview"/><br/><sub><b>Ops console:</b> every pickup adds up</sub></td>
<td width="50%"><img src="docs/major_project/figures/shots/fig-compare.png" alt="A/B scenario comparison"/><br/><sub><b>A | B comparison:</b> two synced maps, same households</sub></td>
</tr>
<tr>
<td><img src="docs/major_project/figures/shots/twin_sens.png" alt="Sensitivity analysis"/><br/><sub><b>Sensitivity:</b> which assumptions drive the result</sub></td>
<td><img src="docs/major_project/figures/shots/verify_ok.png" alt="Verify a collection record"/><br/><sub><b>Verify:</b> anyone can check a signed record</sub></td>
</tr>
</table>

<sub>All bookings in the screenshots are local demo data.</sub>

## 📊 What the twin shows

Survey-driven proof-of-concept scenarios (mean of Monte Carlo runs, same simulated population):

| Scenario | Participation | Devices collected | vs status quo |
|---|:---:|:---:|:---:|
| **A** · Status quo: 3 drop-off centres | 28% | 1,700 | baseline |
| **B** · 6 optimised centres | 33% | 2,067 | +22% |
| **C** · 3 centres + doorstep pickup (1 van) | 65% | 4,472 | **+163%** |
| **D** · C + instant cash + certified data deletion | 75% | 5,257 | +209% (but 2.4-day waits) |
| **E** · D with 2 vans | **78%** | **5,457** | **+221%**, near-zero wait |

> [!NOTE]
> Moving more drop-off centres helps a little. **Coming to the door** is what changes behaviour, and data-deletion
> plus instant cash adds more only if there's enough van capacity.

> [!WARNING]
> These compare scenarios under stated assumptions. **They are not forecasts.** With 76 survey responses (target 250),
> survey sampling is the largest source of uncertainty. Run the sensitivity dialog to see the spread.

## 🚀 Quick start

> **Requirements:** Python 3 (standard library only) and a browser. Node.js is only needed for the JS tests.

```bash
git clone https://github.com/Dupahar/ecotrace.git && cd ecotrace
python poc/pipeline/build_data.py ewaste.xlsx      # survey -> poc/dashboard/data.js (already built)
python twin/pipeline/fetch_buildings.py            # optional: re-fetch footprints (~46 MB download)
python twin/server.py                              # http://127.0.0.1:8765/  (local mode: no login, you are admin)
```

| Page | URL | Who uses it |
|---|---|---|
| 🏠 Website | `/` | Public landing page with live impact counters, privacy promise, FAQ |
| 📦 Book + track | `/book` | Residents: 3-step booking, live van ETA, cancel, PDF collection record |
| ✅ Verify | `/verify` | Anyone: checks a signed collection-record number |
| 🚐 Driver app | `/driver` | Drivers: stops by distance, collect (counts, weight, data wipe), GPS sharing |
| 🖥️ Ops console | `/ops` | Dispatchers/admins: overview, bookings + live map, recycler manifests, audit log, CSV export, team |
| 🗺️ Digital twin | `/twin/` | Planners and dispatchers |
| 📊 Survey dashboard | `/poc/` | Survey insights with 95% CIs, scenario levers, comparison |

<details>
<summary><b>📱 Using phones on the same Wi-Fi</b></summary>
<br/>

Start the server with passwords set (`ECOTRACE_DISPATCHER_PASSWORD`, `ECOTRACE_DRIVER_PASSWORD`) and `--lan`, then open
`http://<this-PC's-IP>:8765/`. Phones only allow live GPS on https or localhost pages; over plain http, residents and
drivers tap the map instead.
</details>

<details>
<summary><b>🔍 What's real and what's synthetic</b></summary>
<br/>

| Layer | Source |
|---|---|
| Household behaviour | **Survey**: 76 responses (`ewaste.xlsx`), resampled with replacement |
| Service area | 17 survey PIN codes **geocoded** with OpenStreetMap Nominatim (58 of 76 responses) |
| Buildings | **263,572 real footprints**, Microsoft Global ML Building Footprints (ODbL 1.0) |
| Household ↔ building | **Synthetic**, weighted by footprint area and distance from the PIN location |
| Building heights | **Illustrative** (1–4 floors); the footprint data has no heights here |
| Roads and routes | **OSRM / Mapbox** road network, falling back to straight line × 1.3 |
| Bookings, GPS, collections | **Live** from the booking page and driver app (SQLite + server-sent events) |
| Speeds, shifts, capacities, patience | **Assumptions**: labelled and editable in the app |

</details>

## 🔐 Security & privacy

| | |
|---|---|
| **Residents** | No account, no name, no phone number: a booking is a map pin, item counts and a slot. Each resident sees only their own booking (private token) and the van assigned to it. |
| **Staff** | Named accounts (admin / dispatcher / driver), scrypt password hashes, server-side sessions, audit log with the acting user |
| **Records** | Collection-record numbers are HMAC-signed; `/verify` rejects altered numbers |
| **Web** | Allow-listed static files, strict CSP, HSTS, nosniff, frame-deny, Subresource Integrity for MapLibre, CSV-injection neutralised |
| **Abuse** | Rate limits on booking, login (per IP and per username) and verification; JSON-only API blocks cross-site form posts |

## 🧪 Tests

| Suite | Command | Tests |
|---|---|---|
| Twin engine | `node --test twin/tests/engine.test.js` | 15 |
| Server | `python twin/tests/test_server.py` | 17 |
| POC simulation | `node --test poc/tests/sim.test.js` | 8 |
| POC pipeline | `python -m unittest discover -s poc/tests` | 7 |
| Browser | `node twin/tests/browser_check.js <url> <outDir> '<steps>'` | real clicks in headless Edge/Chrome |

## ☁️ Deployed on AWS

```
viewer ──https──▶ CloudFront ──http + secret header──▶ EC2 t4g.micro (Amazon Linux 2023, systemd socket activation)
                                                        └─ daily + pre-deploy SQLite backups ──▶ S3 (encrypted, versioned, 35 days)
```

`twin/deploy/deploy_aws.py` creates and manages everything (`status`, `update` with automatic rollback, `upgrade`,
`backup`, `reset-data`, `teardown`), and `twin/deploy/smoke_test.py` runs 45 read-only checks against a deployment.
Full details, remaining risks and cost (about $8/month): **[twin/README.md](twin/README.md#deployed-on-aws-ap-south-1-mumbai)**.

## 🗂️ Project structure

```
poc/                 Survey pipeline + offline dashboard (plain JS/SVG, no libraries)
  pipeline/          build_data.py: xlsx/csv → cleaned JSON, Wilson 95% CIs, data-quality flags
  dashboard/         sim.js (seeded simulation engine), charts, scenario comparison
twin/                Live digital twin + the real service
  server.py          standard-library HTTP server: accounts, bookings, SSE, PDFs, verify, manifests
  engine.js          agent-based engine (households, vans, queues, matched random draws)
  view2d.js view3d.js  MapLibre map and CesiumJS globe
  site/              landing page, booking + tracking, driver app, ops console
  pipeline/          PIN geocoding + building-footprint download
  deploy/            AWS deployment, instance setup, smoke tests
docs/                Synopsis, major-project report, startup research report, pitch deck, launch video
ewaste.xlsx          Anonymous survey export (no names or contact details)
```

## 📚 Documents

| | |
|---|---|
| 📄 Project synopsis | [PDF](docs/EcoTrace_Project_Synopsis.pdf) |
| 📘 Major project report | [PDF](docs/major_project/EcoTrace_Major_Project_Report.pdf) |
| 📈 Startup research report | [PDF](docs/startup/EcoTrace_Startup_Research_Report.pdf) |
| 🎤 Pitch deck | [PDF](docs/startup/EcoTrace_Pitch_Deck.pdf) · [classic](docs/startup/EcoTrace_Pitch_Deck_classic.pdf) |
| 🔬 Component docs | [twin/README.md](twin/README.md) · [poc/README.md](poc/README.md) |

## ⚠️ Known limitations

- **Not forecasts.** Outputs compare scenarios under stated assumptions; survey sampling is the largest source of error.
- **Not modelled:** costs, emissions, recycler capacity, time-of-day traffic, informal collectors.
- **Not tested:** Mapbox and Cesium ion with real keys, and GPS from a real phone over https.

## 📜 License

Code is released under the **[MIT License](LICENSE)**. Copyright © 2026 Dupahar.

Data and services used: building footprints © Microsoft, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/) ·
geocoding and map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors · basemap tiles © CARTO.

<div align="center">
<br/>
<sub>♻️ Old gadgets deserve a proper send-off.</sub>
</div>
