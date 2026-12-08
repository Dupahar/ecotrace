# EcoTrace — Live Digital Twin

A digital twin of household e-waste collection in Jammu, set on real building footprints. It has:
- **Synthetic demand**, driven by the survey answers
- **Real demand** from a booking page
- **Real vans** that report GPS from a driver app
- **A sensitivity analysis and a side-by-side scenario comparison**, so you can see which assumptions drive the results

## Run it

```bash
cd "Digital Twin"                                        # the folder containing poc/ and twin/
python poc/pipeline/build_data.py ewaste.xlsx   # survey -> poc/dashboard/data.js
python twin/pipeline/fetch_buildings.py                  # PIN geocoding + building footprints (one-off, ~46 MB download)
python twin/server.py                                    # http://127.0.0.1:8765/  (local mode: no login, you are admin)
```

| Page | URL | Who uses it |
|---|---|---|
| Website | `/` | Public landing page with live impact counters, how it works, privacy promise, FAQ |
| Book + track | `/book` | Residents: 3-step booking, live tracking with van ETA, cancel, PDF collection record |
| Verify | `/verify` | Anyone: checks a signed collection-record number |
| Driver app | `/driver` | Drivers: stops by distance, collect (counts, weight, data wipe), GPS sharing |
| Ops console | `/ops` | Dispatchers/admins: overview + charts, bookings + live map, recycler manifests, audit log, CSV export, team |
| Digital twin | `/twin/` | Planners and dispatchers |
| Survey dashboard | `/poc/` | Dispatchers |

Server code: `server.py` (standard library), `pdfdoc.py` (PDF records and manifests), `ops_backup.py` (S3 backups); front end in `site/`.

**Using phones on the same Wi-Fi:** start the server with passwords set (`ECOTRACE_DISPATCHER_PASSWORD`, `ECOTRACE_DRIVER_PASSWORD`) and `--lan`, then open `http://<this-PC's-IP>:8765/`.
- Phones only allow "use my location" and live GPS on https or localhost pages. Over plain http, residents and drivers tap the map instead.
- For real GPS from phones, serve the app over https (for example through a tunnel). I haven't set that up.

You need Python 3 (standard library only), a browser and internet access for the map libraries and tiles. Nothing else needs installing.

## What's real and what's synthetic

| Layer | Source |
|---|---|
| Household behaviour (willingness, motivators, barrier, devices, channel, travel distance) | **Survey**: 76 responses (`ewaste.xlsx`), resampled with replacement |
| Service area | 17 survey PIN codes (58 of 76 responses) **geocoded** by OpenStreetMap Nominatim. 17 other PIN codes are more than 40 km away or could not be placed, and are excluded. |
| Buildings | **263,572 real footprints**, Microsoft Global ML Building Footprints (ODbL 1.0). OpenStreetMap is far sparser here (only ~2,160 buildings in the original, smaller study area). |
| Which household lives in which building | **Synthetic**. Buildings are weighted by footprint area and distance from the PIN location. |
| Building heights | **Illustrative** (1–4 floors). The footprint data has no heights for this area. |
| Roads and routes | **OSRM / Mapbox** road network. Falls back to straight line × 1.3. |
| Real bookings, GPS, collections | **Live** from the booking page and driver app (SQLite + server-sent events) |
| Speeds, shifts, capacities, patience, device weights; turning answers into probabilities | **Assumptions and placeholders**. See *Sensitivity* and *Data provenance* in the app. |

## Features
- **Live map**: trucks turn to face their direction of travel and leave trails along the roads they drove. Pulses mark each event, the map shades for night, buildings are drawn in 3D, and there's a heatmap and a profile popup for every household.
- **3D globe** (CesiumJS): building boxes, oriented vans, and lighting that follows the simulated sun. Adding a Cesium ion key adds satellite imagery, terrain and OpenStreetMap 3D buildings.
- **A | B comparison**: two synced maps run the same households under the same random draws. Each household has its own random stream, so a difference between A and B comes from the scenario, not from noise. The panel shows B − A with better/worse markers.
- **Sensitivity analysis** (runs in a Web Worker, about 83 simulations): a tornado chart of 10 assumptions plus a **survey-sampling bootstrap**. With only 76 responses (target N = 250), survey sampling is still a major source of uncertainty; run the dialog to see the current spread next to the assumption bars.
- **Live link**:
  - A booking appears in the twin instantly and gets served first.
  - The resident's page updates live: booked → van assigned → collected.
  - When a driver claims a booking, the simulated fleet stands down.
  - When a driver confirms a pickup, the twin marks it collected.
  - "Delete all demo bookings" clears the server and the twin.
- **Live clock** mode: fast-forwards to the current local time, then runs in real time.

## Tests
| Suite | Command | Tests |
|---|---|---|
| Engine | `node --test tests/engine.test.js` | 15: conservation, determinism, capacity, matched random draws, building placement, real-booking lifecycle, driver claim, trails, sensitivity |
| Server | `python tests/test_server.py` | 17: static allow-list + security headers, gzip/ETag, accounts/sessions/roles, keep-alive identity isolation, team management, full lifecycle (live events, collect, wipe, PDF record, verify, manifest, analytics, CSV), CSV-injection, cancel rules, twin compatibility, rate limits, origin secret, schema migration |
| Browser | `node tests/browser_check.js <url> <outDir> '<steps>'` | Headless Edge/Chrome check, driven by real clicks |

## Deployed on AWS (ap-south-1, Mumbai)

`deploy/deploy_aws.py` creates and manages everything. Resource IDs are recorded in `deploy/aws-manifest.json`, which contains no secrets.

```
viewer --https--> CloudFront --http:8765 + secret header--> EC2 t4g.micro (Amazon Linux 2023, systemd socket activation)
                                                              └─ daily + pre-deploy SQLite backups -> S3 (encrypted, versioned, 35 days)
```

| Command | What it does |
|---|---|
| `python twin/deploy/deploy_aws.py status` | Shows the URLs and resource IDs |
| `python twin/deploy/deploy_aws.py update` | Uploads a versioned bundle; on the instance: backup → install → health check → automatic rollback (via SSM; there's no SSH) |
| `python twin/deploy/deploy_aws.py upgrade` | Applies infrastructure changes (secrets, IAM, backup lifecycle, alarms), then `update` |
| `python twin/deploy/deploy_aws.py backup` | On-demand backup to S3 |
| `python twin/deploy/deploy_aws.py reset-data --yes` | Backs up, archives the live database on the instance, starts empty |
| `python twin/deploy/deploy_aws.py teardown` | Deletes everything it created |
| `python twin/deploy/smoke_test.py <https-url> [origin-ip] [--write]` | 45 read-only checks (52 with `--write`, which runs book → collect → record → verify). Passwords via `ECO_DISPATCH` / `ECO_DRIVER` env vars |

**Passwords** are stored in SSM Parameter Store:
```
aws ssm get-parameter --region ap-south-1 --with-decryption --name /ecotrace/dispatcher-password --query Parameter.Value --output text
aws ssm get-parameter --region ap-south-1 --with-decryption --name /ecotrace/driver-password --query Parameter.Value --output text
```
These only **bootstrap** the accounts `dispatcher` (role admin) and `driver` on first start. After that, people have their own accounts (ops console → Team); admins reset passwords there, or on the instance with `python3 twin/server.py --set-password <user>`.

**Security:**
- Only allow-listed files are served; strict Content-Security-Policy, HSTS, nosniff, frame-deny; MapLibre loaded with Subresource Integrity.
- Named staff accounts (admin / dispatcher / driver), scrypt password hashes, server-side sessions (sign-out and disabling take effect immediately), audit log with the acting user.
- Residents can see only their own booking (private token) and only the van assigned to it.
- Collection-record numbers are HMAC-signed; `/verify` rejects altered numbers.
- Booking, login (per IP and per username) and verification are rate-limited; JSON-only API blocks cross-site form posts; CSV export neutralises formula injection.
- The instance accepts traffic only from CloudFront's IP ranges, and only with the secret header. Hardened systemd unit (no capabilities, read-only system, private /tmp).
- Self-healing: CloudWatch alarms auto-recover (host failure) or reboot (instance failure).

**Remaining risks:**
- The CloudFront → EC2 leg is plain HTTP. Closing it needs a domain name and a certificate.
- No WAF (skipped to keep cost down; app-level rate limits only).
- SQLite on one instance: fine for a pilot, with backups, but no high availability.

**Approximate cost:** t4g.micro about $4.09/month, public IPv4 about $3.65/month, plus an 8 GB gp3 disk and low CloudFront traffic. Run `teardown` when you no longer need it.

## Known limitations
- **Not tested:** Mapbox and Cesium ion with real keys (none were available), and GPS from a real phone.
- **Local mode** (`python twin/server.py` without passwords) has no login and binds to 127.0.0.1 only.
- **Not forecasts:** outputs compare scenarios under stated assumptions. Survey-sampling uncertainty is currently the largest source of error.
- **Not modelled:** costs, emissions, recycler capacity, traffic by time of day, informal collectors.
