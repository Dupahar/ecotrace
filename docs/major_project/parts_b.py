"""Chapters 4 to 6: System Design, Implementation, Testing and Validation."""


def build(r):
    ch4(r)
    ch5(r)
    ch6(r)


# ======================================================================= CHAPTER 4
def ch4(r):
    r.chapter(4, "System Design")
    r.p("EcoTrace has three layers: a data pipeline that turns the survey export into clean, documented data; a simulation "
        "layer (the survey dashboard and the live Digital Twin) that turns survey answers into operational outcomes; and an "
        "operating platform that takes real bookings, tracks vans and records collections. This chapter describes the design "
        "of each layer and the decisions behind it.")

    r.h2("4.1 Architecture Overview")
    r.p("{f:arch} shows the components and how they communicate. Five kinds of user reach the system through web pages "
        "served by one Python program, <c>server.py</c>. The server exposes a JSON API, pushes live updates with server-sent "
        "events (SSE), stores operational data in SQLite and serves the static data files produced by the pipelines. Map "
        "tiles, routing and the map libraries are called directly from the browser.")
    r.fig("arch", "f4_architecture.png", "System architecture of EcoTrace", 6.2)
    r.p("Four design principles guided the architecture:")
    r.bullets([
        "<b>Few dependencies.</b> The server uses only the Python standard library and the dashboard uses plain JavaScript "
        "and SVG. There is no build step, which keeps the system easy to install, audit and hand over to the next team.",
        "<b>One model, two hosts.</b> The simulation engine runs unchanged in the browser (for interactive use) and in Node.js "
        "(for tests and batch experiments), so the numbers in this report come from the same code a planner uses.",
        "<b>Provenance on screen.</b> Every input is labelled as survey-derived, real, synthetic, live or assumed, so a reader "
        "of a chart can tell what kind of number they are looking at.",
        "<b>Privacy by default.</b> The platform does not ask for names or phone numbers, and a resident's view is limited to "
        "their own booking through an unguessable token.",
    ])

    r.h2("4.2 Data Pipeline")
    r.p("{f:pipeline} traces the survey data from the Google Forms export to the outputs. The export is an .xlsx file, "
        "which is a zip archive of XML parts; the pipeline reads the sheet XML directly so that no spreadsheet library is "
        "needed. It then maps questions to fields, splits multiple-choice answers, repairs swapped timestamps, cleans PIN "
        "codes and flags answers that exceed a question's choice limit. The cleaned records go to <c>survey_clean.json</c> "
        "and to a JavaScript data file for the offline dashboard. A second pipeline geocodes the PIN codes and downloads the "
        "building footprints for the service area.")
    r.fig("pipeline", "f4_pipeline.png", "Survey and geography data pipelines", 6.2)
    r.p("{t:prov} classifies every input of the Digital Twin by where it comes from. This table is also shown inside the "
        "application, because the most common way to misuse a simulation is to forget which of its numbers were measured.")
    r.table("prov", "Provenance of Digital Twin inputs", ["Input", "Source", "Status"], [
        ["Household behaviour: willingness, motivators, barrier, stored devices, device types, channel, distance",
         "Survey responses (n = 76), resampled with replacement", "Measured (small sample)"],
        ["Service area", "17 survey PIN codes geocoded with Nominatim {c:osm}", "Real"],
        ["Building locations and footprint areas", "Microsoft Global ML Building Footprints, 263,572 in the area {c:msbuildings}", "Real"],
        ["Which household occupies which building", "Weighted random placement", "Synthetic"],
        ["Road distances and routes", "OSRM {c:luxen2011}, or straight line × 1.3", "Real network / fallback"],
        ["Bookings, van GPS, collections", "Booking page and driver app", "Live"],
        ["Conversion from stated willingness to action; incentive lifts", "Model assumptions ({t:assump})", "Assumed"],
        ["Speeds, shift hours, capacities, patience, device weights", "Placeholder values ({t:assump})", "Assumed"],
    ], widths=[2.4, 2.4, 1.1], font=9.5)

    r.h2("4.3 Digital Twin Model")
    r.p("The model is an agent-based, discrete-event simulation {c:macal2010,law2015}. Agents are households, vans and "
        "drop-off centres. Time advances from event to event through a priority queue (a binary min-heap keyed on event time, "
        "first-in-first-out among equal times). This section describes each rule in the order a household meets it.")
    r.h3("4.3.1 Synthetic population on real buildings")
    r.p("The default population has 3,000 households. Each household is assigned to a PIN-code anchor with probability "
        "proportional to the number of survey responses from that PIN code, then placed on a real building near the anchor. "
        "Building j near anchor a is chosen with weight given by {e:place}, where <i>A</i><sub>j</sub> is the footprint area in "
        "square metres, <i>d</i><sub>aj</sub> the distance from the anchor and σ = 1.2 km; buildings beyond 3σ are ignored.")
    r.eq("place", "<i>w</i><sub>j</sub> = min(400, max(30, <i>A</i><sub>j</sub>)) × exp( − <i>d</i><sub>aj</sub>² / (2σ²) )")
    r.p("Clamping the area between 30 and 400 m² lets larger buildings hold more households without letting a few "
        "very large footprints dominate. Each household then copies the answers of one respondent drawn at random with "
        "replacement. Its number of stored devices is drawn uniformly within the respondent's band (for example 3 to 5), "
        "and “Not sure” becomes 1 or 2. Device types are drawn from the types the respondent owns, and each type "
        "has an illustrative weight (for example 0.2 kg for a phone, 2.5 kg for a laptop, 45 kg for a refrigerator or "
        "washing machine).")
    r.h3("4.3.2 Probability of acting")
    r.p("A household's probability of handing in its devices within the 30-day planning horizon is given by {e:prob}.")
    r.eq("prob", "<i>p</i><sub>i</sub> = min( 0.95,  <i>p</i><sub>w(i)</sub> × ( 1 + λ<sub>m</sub><i>M</i><sub>i</sub> + λ<sub>b</sub><i>B</i><sub>i</sub> ) )")
    r.p("Here <i>p</i><sub>w(i)</sub> is the base probability for the household's answer to Q10 (0.80 for “Definitely "
        "yes”, 0.50 for “Probably yes”, 0.25 for “Not sure”, 0.10 for “Probably not” and 0 "
        "for “Definitely not”), <i>M</i><sub>i</sub> is the number of the household's chosen motivators that the scenario "
        "offers, <i>B</i><sub>i</sub> is 1 if the scenario removes its main barrier, and the lifts are λ<sub>m</sub> = 0.25 and "
        "λ<sub>b</sub> = 0.5. All of these values are assumptions; Chapter 6 shows how much each one matters. The "
        "mapping from levers to answers is explicit: offering instant cash matches the “Instant cash / UPI” "
        "motivator and removes the “resale value” barrier, certified data deletion removes the “personal "
        "data” barrier, an awareness campaign removes “do not know where”, and doorstep pickup or a centre "
        "within 1 km removes “too far away”.")
    r.p("The moment of decision is drawn from an exponential clock that runs only during active hours (08:00 to 21:00, "
        "A = 780 minutes a day). The rate is chosen so that the chance of deciding within the horizon H = 30 days equals "
        "p<sub>i</sub>, as {e:rate} shows.")
    r.eq("rate", "λ<sub>i</sub> = − ln(1 − <i>p</i><sub>i</sub>) / (<i>H</i> × <i>A</i>),   so   P(<i>T</i> ≤ <i>HA</i>) = 1 − exp(−λ<sub>i</sub><i>HA</i>) = <i>p</i><sub>i</sub>")
    r.h3("4.3.3 Channel choice")
    r.p("When a household decides, it chooses a channel by the rule in {f:decision}. If doorstep pickup is offered and the "
        "household prefers it, or no centre lies within its maximum travel distance, it joins the doorstep queue. Otherwise, "
        "if a centre is within reach, it travels there at 15 km/h and hands in its devices during opening hours (10:00 to "
        "19:00). If neither channel is available its demand is recorded as unmet and stays blocked until the network changes, "
        "for example when a planner adds a centre. Maximum travel distance comes from Q9; “Prefer doorstep pickup” is "
        "read as 0.5 km.")
    r.fig("decision", "f4_decision.png", "Decision and channel-choice logic of a simulated household", 5.2)
    r.h3("4.3.4 Doorstep operations")
    r.p("Requests wait in a first-in-first-out queue in which real bookings from the platform are always served first. Every "
        "15 simulated minutes during the van shift (09:00 to 18:00) an idle van takes the oldest request and adds the "
        "nearest waiting requests one at a time, up to 12 stops or 60 devices. The stops are then ordered by the "
        "nearest-neighbour heuristic from the depot {c:rosenkrantz1977}, and the trip is trimmed until its estimated "
        "duration (distance at 18 km/h plus 6 minutes per stop) ends within 30 minutes of the shift end. Road routes come "
        "from OSRM {c:luxen2011}; if routing fails the straight-line distance is multiplied by a road factor of 1.3. A "
        "simulated request that waits more than three days is cancelled.")
    r.h3("4.3.5 Placement of drop-off centres")
    r.p("Centres can be placed by hand on the map or optimised by k-means clustering of households that hold devices, "
        "seeded with the k-means++ rule {c:arthur2007}. The algorithm minimises the sum of squared distances from each "
        "household to its nearest centre, shown in {e:kmeans}, and runs for 40 iterations.")
    r.eq("kmeans", "min over <i>c</i><sub>1</sub>, …, <i>c</i><sub>k</sub> :  Σ<sub>i</sub> min<sub>j</sub> ‖ <i>x</i><sub>i</sub> − <i>c</i><sub>j</sub> ‖²")
    r.h3("4.3.6 Random numbers and fair comparison")
    r.p("The engine uses the small, fast mulberry32 generator with an explicit seed, so every run can be reproduced. In "
        "addition, each household has its own random stream derived from the global seed and its identifier. When two "
        "scenarios are compared, a lever that does not affect a household leaves its draws unchanged, so a difference "
        "between scenario A and scenario B comes from the scenario and not from noise. This is the common random numbers "
        "technique described by Law {c:law2015}.")
    r.h3("4.3.7 Assumption register")
    r.p("{t:assump} lists the default values of every assumption together with the range tested in the sensitivity "
        "analysis. These values are placeholders chosen to be plausible, not measured; replacing them with observed values "
        "from a pilot is the first item of future work.")
    r.table("assump", "Assumption register of the Digital Twin (defaults from <c>twin/engine.js</c>)",
            ["Parameter", "Default", "Range tested"], [
                ["Base probability: Definitely / Probably yes / Not sure / Probably not / Definitely not", "0.80 / 0.50 / 0.25 / 0.10 / 0", "Scaled ×0.5 to ×1.5"],
                ["Lift per matched motivator (λ_m)", "0.25", "0.10–0.40"],
                ["Lift when main barrier removed (λ_b)", "0.50", "0.25–0.75"],
                ["Maximum probability", "0.95", "fixed"],
                ["Household spread around PIN anchor (σ)", "1.2 km", "0.8–2.0 km"],
                ["Road factor over straight line", "1.3", "1.15–1.5"],
                ["Travel limit if “prefer doorstep”", "0.5 km", "0.25–1.5 km"],
                ["Van speed", "18 km/h", "12–25 km/h"],
                ["Service time per stop", "6 min", "4–10 min"],
                ["Stops per trip; van capacity", "12; 60 devices", "6–18 stops"],
                ["Doorstep patience before cancelling", "3 days", "1–7 days"],
                ["Van shift; household active hours; centre hours", "09–18; 08–21; 10–19", "fixed"],
                ["Device weights (kg): phone, laptop, tablet, TV, fridge/washer, cables, batteries, other",
                 "0.2, 2.5, 0.5, 10, 45, 0.2, 0.3, 2", "tested through kg per pickup in Section 7.8"],
            ], widths=[3.2, 1.6, 1.2], font=9.5)

    r.h2("4.4 Operating Platform Design")
    r.h3("4.4.1 Roles and pages")
    r.p("The platform has a public landing page, a booking and tracking page for residents, a verification page for anyone, "
        "a driver app, an operations console and the two planning tools. Staff accounts have one of three roles: admin, "
        "dispatcher or driver. Residents do not have accounts; they receive a private link to their booking.")
    r.h3("4.4.2 Booking lifecycle")
    r.p("A booking moves through the states in {f:lifecycle}. It starts as <i>pending</i>, becomes <i>assigned</i> when a "
        "dispatcher or driver takes it, <i>collected</i> when the driver records the pickup (with weight and data-wipe "
        "details), and <i>handed_over</i> when it is included in a manifest for a recycler. A booking can be cancelled only "
        "while it is pending or assigned; a resident cancels through the private link and staff must give a reason. When "
        "the driver records the collection, the server creates a signed record number that the public verification page "
        "can check.")
    r.fig("lifecycle", "f4_lifecycle.png", "Booking lifecycle and the signed collection record", 6.0)
    r.h3("4.4.3 Database design")
    r.p("SQLite holds six tables ({f:schema}). <c>bookings</c> is the central table; it stores the pin, the device counts "
        "as a small JSON object, the slot, the lifecycle timestamps and actors, the wipe details and the record number. "
        "<c>manifests</c> groups collected bookings for hand-over to a recycler. <c>users</c> and <c>sessions</c> implement "
        "staff accounts; only a hash of each session token is stored. <c>vans</c> holds the latest GPS position of each van "
        "and <c>events</c> is an append-only audit log with the acting user. Schema changes are applied by numbered "
        "migrations, and a test confirms that a database from the earlier version upgrades in place.")
    r.fig("schema", "f4_schema.png", "Database schema of the operating platform", 6.2)
    r.h3("4.4.4 Application programming interface")
    r.p("{t:api} lists the main endpoints. Public endpoints need no login but are rate-limited; staff endpoints require a "
        "session with the right role.")
    r.table("api", "Main API endpoints of <c>server.py</c>", ["Method and path", "Access", "Purpose"], [
        ["POST /api/bookings", "Public", "Create a booking; returns its id and private token"],
        ["GET /api/public/bookings/{id}", "Resident (token)", "Booking status and, if assigned, the live position of its van"],
        ["POST /api/public/bookings/{id}/cancel", "Resident (token)", "Cancel while pending or assigned"],
        ["GET /api/public/bookings/{id}/certificate.pdf", "Resident (token)", "PDF collection record"],
        ["GET /api/public/stats; /api/public/stream", "Public", "Impact counters; live updates for the landing page"],
        ["GET /api/bookings; PATCH /api/bookings/{id}", "Staff", "List, assign, reassign or release bookings"],
        ["POST /api/bookings/{id}/collect, /wipe, /cancel", "Driver / dispatcher", "Record collection, data wipe, cancellation"],
        ["GET /api/vans; POST van position", "Staff / driver", "Fleet positions for the console and twin"],
        ["GET, POST /api/manifests", "Dispatcher", "Recycler hand-over manifests"],
        ["GET /api/analytics; /api/events; CSV export", "Dispatcher", "Charts, audit log, data export"],
        ["GET, POST /api/users", "Admin", "Team management"],
        ["GET /api/stream", "Staff", "Server-sent events for console and twin"],
        ["GET /api/health", "Monitoring", "Health check used by deployment"],
    ], widths=[2.5, 1.3, 2.1], font=9.3)

    r.h2("4.5 Security Design")
    r.p("The threat model is modest but real: the platform is on the public internet, holds locations of homes, and issues "
        "records that someone might want to forge. {t:sec} maps each risk to its control.")
    r.table("sec", "Security risks and controls", ["Risk", "Control"], [
        ["Stolen password database", "Passwords stored only as scrypt hashes with a random salt {c:rfc7914}"],
        ["Session theft or misuse", "Random session tokens stored hashed on the server; sign-out and account disabling take effect immediately"],
        ["Forged collection record", "Record number carries an HMAC-SHA256 tag over booking id and collection time {c:rfc2104}; /verify rejects altered numbers"],
        ["Residents seeing each other's data", "Each booking has an unguessable token; a resident sees only that booking and only its assigned van"],
        ["Automated abuse", "Rate limits on booking, login (per IP and per username) and verification"],
        ["Cross-site attacks", "JSON-only API, strict Content Security Policy, HSTS, no framing, allow-listed static files"],
        ["Spreadsheet formula injection in exports", "CSV cells that start with formula characters are neutralised"],
        ["Direct access to the server bypassing the CDN", "Instance accepts traffic only from CloudFront address ranges and only with a secret header"],
        ["Personal data on collected devices", "Wipe status, method, time and operator recorded per booking {c:nist80088}"],
    ], widths=[2.0, 3.9], font=9.5)

    r.h2("4.6 User Interface Design")
    r.p("The resident pages were designed for a phone first, because that is how the survey reached people. Booking takes "
        "three steps: drop a pin on the map (or use the phone's location), choose items, then choose a time slot and whether "
        "to wipe data. The confirmation page becomes a tracking page with a four-step progress bar (booked, van on the way, "
        "collected, with recycler) and an estimated arrival time once a van is assigned. The two most requested features "
        "in Q11, locating a centre and booking a doorstep collection, are reached from the landing page in one tap.")
    r.p("The operations console is designed for a desktop and is organised as tabs: overview with charts, bookings with a "
        "live map, recycler hand-over, audit log and team. The Digital Twin uses a three-column layout: scenario levers on "
        "the left, the map in the centre and indicators with charts and an event feed on the right. A provenance panel on "
        "the left reminds the user that behaviour comes from 76 respondents and that other inputs are assumptions.")

    r.h2("4.7 Deployment Design")
    r.p("{f:deploy} shows the deployment on Amazon Web Services in the Mumbai region (ap-south-1). Viewers reach the site "
        "over HTTPS through CloudFront, which forwards requests to a single EC2 t4g.micro instance running Amazon Linux 2023. "
        "The server is started by systemd socket activation under a hardened unit. Secrets (staff bootstrap passwords, the "
        "session key, the record-signing key and the origin header secret) are held in SSM Parameter Store and never stored "
        "in the code. The database is backed up daily and before every deployment to an encrypted, versioned S3 bucket with "
        "35-day retention, and two CloudWatch alarms recover or reboot the instance on failure.")
    r.fig("deploy", "f4_deployment.png", "Deployment architecture on Amazon Web Services", 6.0)
    r.p("One known gap is recorded in the design: the link between CloudFront and the instance uses plain HTTP protected by "
        "the secret header and IP allow-list. Closing it needs a domain name and a certificate, which the prototype does not "
        "yet have.")


# ======================================================================= CHAPTER 5
def ch5(r):
    r.chapter(5, "Implementation")
    r.p("This chapter describes how the design was built. It lists the technology stack and code organisation, explains "
        "the key algorithms with short excerpts from the source code, and shows each part of the system as it runs.")

    r.h2("5.1 Technology Stack")
    r.table("stack", "Technology stack and the reason for each choice", ["Layer", "Technology", "Reason"], [
        ["Survey pipeline", "Python 3, standard library (zipfile, xml, json, csv)", "Runs anywhere; no spreadsheet library needed"],
        ["Statistics and figures", "Python with SciPy, NumPy, Matplotlib", "Standard, citable implementations"],
        ["Simulation engine", "JavaScript (ES2020), runs in browser and Node.js", "Interactive use and batch tests share one engine"],
        ["Survey dashboard", "Plain JavaScript and SVG", "Works offline from a local file"],
        ["Live twin maps", "MapLibre GL JS {c:maplibre}; CesiumJS {c:cesium} for 3D", "Open-source map rendering with vector tiles"],
        ["Routing", "OSRM public service {c:luxen2011}", "Road routes on OpenStreetMap data without a key"],
        ["Server", "Python http.server, sqlite3, hashlib, hmac", "No third-party packages to patch or audit"],
        ["PDF records", "Small in-house PDF writer (pdfdoc.py)", "Avoids a heavy dependency for two document types"],
        ["Tests", "node:test; Python unittest; headless Edge via DevTools protocol", "Built into the runtimes"],
        ["Cloud", "AWS CloudFront, EC2, S3, SSM, CloudWatch; boto3 deployment script", "Low cost, managed HTTPS and backups"],
    ], widths=[1.4, 2.4, 2.1], font=9.5)

    r.h2("5.2 Code Organisation")
    r.p("{t:loc} shows the main parts of the code base and their size in lines (including comments and blank lines). The "
        "total is roughly 8,400 lines excluding the generated data file. Keeping the engine separate from the views made it "
        "possible to test the model without a browser.")
    r.table("loc", "Code organisation", ["Part", "Files", "Lines"], [
        ["Survey pipeline", "poc/pipeline/build_data.py", "280"],
        ["Survey dashboard and first-version model", "poc/dashboard/sim.js, app.js, charts.js, index.html, style.css", "1,329"],
        ["Twin engine and sensitivity analysis", "twin/engine.js, sensitivity.js, sensitivity-worker.js", "793"],
        ["Twin views and services", "twin/app.js, view2d.js, view3d.js, services.js, config.js, index.html, style.css", "1,584"],
        ["Server, PDF writer, backup", "twin/server.py, pdfdoc.py, ops_backup.py", "1,542"],
        ["Platform pages", "twin/site/ (landing, book, driver, ops, verify, privacy)", "1,483"],
        ["Geography pipeline", "twin/pipeline/fetch_buildings.py", "184"],
        ["Deployment", "twin/deploy/deploy_aws.py, instance_setup.sh, smoke_test.py", "724"],
        ["Tests", "twin/tests/*, poc/tests/*", "760"],
    ], widths=[1.9, 3.3, 0.7], font=9.5, align="llr")

    r.h2("5.3 Survey Pipeline")
    r.p("The pipeline reads the workbook, normalises answers and produces a summary for every question with Wilson "
        "intervals. The excerpt below is the timestamp repair described in Section 3.5. It acts only when the evidence for a "
        "locale swap is unambiguous, and it returns a log entry for every row it changes.")
    r.code('''def fix_swapped_serial_dates(body, col, records):
    raws = [(row[col] if col < len(row) else "").strip() for row in body]
    serial_idx = [i for i, r in enumerate(raws) if re.fullmatch(r"\\d+(\\.\\d+)?", r)]
    month_first_text = any(
        (m := re.match(r"(\\d{1,2})/(\\d{1,2})/\\d{4}", r)) and int(m.group(2)) > 12 for r in raws)
    repairs = []
    if not serial_idx or not month_first_text:
        return repairs
    parsed = {i: dt.datetime.fromisoformat(records[i]["timestamp"]) for i in serial_idx}
    if any(d.day > 12 for d in parsed.values()):
        return repairs  # pattern not consistent; leave untouched
    for i, d in parsed.items():
        if d.day == d.month:
            continue  # swap is a no-op
        fixed = d.replace(month=d.day, day=d.month)
        records[i]["timestamp"] = fixed.isoformat(timespec="seconds")
        repairs.append({"id": records[i]["id"], "raw": raws[i],
                        "as_read": d.isoformat(timespec="seconds"),
                        "repaired": records[i]["timestamp"]})
    return repairs''', "poc/pipeline/build_data.py (docstring shortened, type hints removed)")

    r.h2("5.4 Simulation Engine")
    r.p("The engine is a single JavaScript class with an event heap. The two functions below implement {e:prob} and "
        "{e:rate}. The first computes a household's probability from its survey answers and the current levers; the second "
        "turns that probability into a decision time measured in active minutes.")
    r.code('''probability(h) {
  const B = this.B, L = this.L;
  const base = B.pWillingness[h.rec.willingness] != null
    ? B.pWillingness[h.rec.willingness] : B.pWillingness['Not sure'];
  const matched = (h.rec.motivators || [])
    .filter(m => MOTIVATORS[m] && MOTIVATORS[m](L, h, B)).length;
  const fixed = BARRIERS[h.rec.barrier] ? BARRIERS[h.rec.barrier](L, h, B) : false;
  return Math.min(B.maxP, base * (1 + B.liftPerMotivator * matched + (fixed ? B.barrierLift : 0)));
}
scheduleDecision(h) {
  h.token++;
  const p = this.probability(h);
  h.p = p;
  if (p <= 0) return;
  const activePerDay = this.S.activeEndMin - this.S.activeStartMin;
  const rate = -Math.log(1 - p) / (this.S.horizonDays * activePerDay);
  const wait = -Math.log(Math.max(h.rng(), 1e-12)) / rate;
  this.heap.push({ t: this.addActiveMinutes(this.now, wait), type: 'decide', h, token: h.token });
}''', "twin/engine.js")
    r.p("The <c>token</c> field solves a subtle problem. When a planner changes a lever in the middle of a run, every idle "
        "household's decision must be rescheduled with its new probability. Instead of searching the heap for old events, "
        "the engine increments the household's token and pushes a new event; when an old event reaches the front of the "
        "heap its token no longer matches and it is ignored.")
    r.p("The sensitivity analysis runs the same engine about 83 times inside a Web Worker so that the page stays "
        "responsive: three replications at the base setting and at the low and high value of each of ten assumptions, plus "
        "20 bootstrap resamples of the survey.")

    r.h2("5.5 Survey Dashboard")
    r.p("The first-version dashboard (<c>/poc/</c>) works from a local file without a server. Its first tab shows every "
        "question as a bar chart with Wilson intervals and headline indicators ({f:dash1}). Its second tab runs the "
        "first-version model on a synthetic 10 × 10 km area with 20 Monte Carlo runs and reports means with 5th to "
        "95th percentiles ({f:dash2}); the five preset scenarios A to E analysed in Chapter 7 come from this tab. A third tab "
        "compares saved scenarios and a fourth lists every assumption with an editable value.")
    r.fig("dash1", "f5_dashboard_survey.png", "Survey dashboard, survey insights tab, built on the 76 responses (screenshot)", 6.2)
    r.fig("dash2", "f5_dashboard_twin.png", "Survey dashboard, scenario tab with preset A (status quo, three centres) "
          "showing 1,700 devices collected in 90 days (screenshot)", 6.2)

    r.h2("5.6 Live Digital Twin")
    r.p("The live twin (<c>/twin/</c>) places 3,000 households on real footprints and animates vans along road routes "
        "({f:twinmap}). Dots are coloured by state: collected by doorstep pickup, dropped at a centre, pending, unmet, or "
        "still holding devices. The right-hand panel shows devices collected, participation, weight recovered, queue length "
        "and mean wait, unmet demand, van kilometres and utilisation, with cumulative charts and a live event feed. The "
        "clock can run at several speeds or follow real time.")
    r.fig("twinmap", "f5_twin_map.png", "Live Digital Twin on Jammu building footprints, simulated day 4, two vans and three "
          "optimised centres (screenshot of a test run)", 6.2)
    r.p("The A | B mode runs two synchronised maps with identical households and random draws ({f:compare}). The panel "
        "lists B minus A for each indicator with better or worse markers. The screenshot was taken during development, "
        "when the model still used the first 14 survey responses; it illustrates the feature, and its numbers are not used "
        "in this report.")
    r.fig("compare", "f5_compare.png", "A | B comparison: scenario A (two vans) against scenario B (four vans, cash and data "
          "deletion), same households and random draws (development screenshot, 14-response data)", 6.2)
    r.p("The 3D view, built with CesiumJS, draws buildings as boxes with illustrative heights because the footprint data "
        "for this area carries no height values. Mapbox and Cesium ion keys are supported but were not available to the team, "
        "so imagery and terrain from those services remain untested.")

    r.h2("5.7 Resident Booking and Tracking")
    r.p("{f:resident} shows the resident journey on a phone, captured on a local test server with seeded demonstration "
        "data. The landing page shows live impact counters read from the booking database. The booking form asks for a map "
        "pin, the items and a slot with an optional data-wipe request, and states what is stored. After a van is assigned, "
        "the tracking page shows its live position and an approximate arrival time.")
    r.fig("resident", "f5_resident.png", "Resident pages on a phone: landing page, step 1 (location), step 3 (slot and data "
          "wipe), and live tracking (demo data)", 6.2)

    r.h2("5.8 Driver App")
    r.p("The driver app lists open stops sorted by distance, shares the phone's GPS position while a trip is active, and "
        "records each collection with item counts, weight and the data-wipe method ({f:driver}). Browsers allow GPS only on "
        "HTTPS pages or on localhost; over plain HTTP the driver taps the map instead.")
    r.fig("driver", "f5_driver.png", "Driver app: stop list with GPS sharing, and the collection form with weight and wipe "
          "method (demo data)", 4.4)

    r.h2("5.9 Operations Console")
    r.p("Dispatchers assign and release bookings, filter by state, area or pending wipes, and export CSV from the bookings "
        "tab, which also shows a live map with waiting and assigned bookings and van positions ({f:ops}). The overview tab "
        "summarises bookings and collections over time ({f:opsov}). Recycler hand-over creates a manifest listing the "
        "collected bookings, their total weight and the recycler's registration number, and the audit log lists every "
        "action with the acting user.")
    r.fig("ops", "f5_ops_bookings.png", "Operations console, bookings tab with live map (demo data)", 6.2)
    r.fig("opsov", "f5_ops_overview.png", "Operations console, overview tab (demo data)", 6.2)

    r.h2("5.10 Signed Collection Records")
    r.p("When a driver records a collection, the server derives a record number from the booking identifier and an "
        "HMAC-SHA256 tag over the identifier and collection time, keyed with a secret held only on the server "
        "{c:rfc2104}. The excerpt shows the two functions. Changing any character of the number makes verification fail, "
        "because the tag can only be recomputed with the key.")
    r.code('''def cert_sig(bid: str, collected_at: float) -> str:
    return hmac.new(CONFIG["cert_key"], f"{bid}|{collected_at:.3f}".encode(),
                    hashlib.sha256).hexdigest()[:8].upper()

def make_cert_no(bid: str, collected_at: float) -> str:
    return f"ET-{bid[1:]}-{cert_sig(bid, collected_at)}"''', "twin/server.py")
    r.p("The resident can download a PDF record ({f:pdf}) and anyone can check a number on the verification page "
        "({f:verify}). Verification compares tags with a constant-time function so that response timing reveals nothing "
        "about the correct tag.")
    r.fig("pdf", "f5_pdf_record.png", "PDF collection record issued after pickup (upper part, demo data)", 4.3)
    r.fig("verify", "f5_verify.png", "Public verification of a signed record number (demo data)", 6.0)

    r.h2("5.11 Deployment Automation")
    r.p("A single script, <c>twin/deploy/deploy_aws.py</c>, creates and manages every cloud resource and records their "
        "identifiers in a manifest file that contains no secrets. {t:deploycmd} lists its commands. Updates are "
        "transactional: the script uploads a versioned bundle, takes a backup, installs, runs a health check and rolls back "
        "automatically if the check fails. Commands run through AWS Systems Manager, so the instance has no SSH access.")
    r.table("deploycmd", "Deployment commands", ["Command", "Effect"], [
        ["status", "Show URLs and resource identifiers"],
        ["update", "Upload a versioned bundle; backup, install, health check, automatic rollback"],
        ["upgrade", "Apply infrastructure changes (secrets, IAM, backup lifecycle, alarms), then update"],
        ["backup", "On-demand backup of the database to S3"],
        ["reset-data --yes", "Back up, archive the live database and start empty"],
        ["teardown", "Delete every resource the script created"],
        ["smoke_test.py <url> [--write]", "45 read-only checks, or 52 including a full book, collect, record and verify cycle"],
    ], widths=[2.0, 3.9], font=9.5)


# ======================================================================= CHAPTER 6
def ch6(r):
    r.chapter(6, "Testing and Validation")
    r.p("Testing answered two different questions. Verification asks whether the software does what the design says; "
        "validation asks whether the model is a good enough picture of reality for its purpose {c:law2015}. EcoTrace can be "
        "verified thoroughly, and this chapter shows how. Its validation is limited by the absence of field data, and the "
        "chapter is explicit about that limit.")

    r.h2("6.1 Test Strategy")
    r.table("levels", "Test levels", ["Level", "Tool", "What is checked"], [
        ["Unit: pipeline", "Python unittest (10 tests)", "Wilson interval values and bounds, answer splitting, timestamp parsing and repair, PIN flags, count consistency"],
        ["Unit: first-version model", "node:test (8 tests)", "Parsing, determinism, conservation, capacity, lever direction, routing heuristic"],
        ["Unit and integration: twin engine", "node:test (15 tests)", "Conservation, determinism, shift rules, fleet effect, building placement, live bookings, common random numbers, sensitivity"],
        ["Integration: server", "Python unittest (17 tests)", "Headers, sessions and roles, lifecycle, records, verification, rate limits, CSV injection, migrations"],
        ["End-to-end: browser", "Headless Edge via DevTools protocol", "Real clicks through booking, assignment, collection and verification; screenshots"],
        ["Deployment smoke test", "smoke_test.py", "45 read-only checks against the live site, 52 with a write cycle"],
    ], widths=[1.6, 1.6, 2.7], font=9.5)

    r.h2("6.2 Test Environment")
    r.p("The automated suites were run for this report on 8 December 2026 on the development laptop (Windows 11, Node.js "
        "22.17.0, Python 3). The server suite starts its own server on a temporary database, so it does not touch real "
        "data. Browser checks were run against a local server with demonstration data.")

    r.h2("6.3 Representative Test Cases")
    r.p("{t:cases} lists a representative selection of the 50 automated tests with their purpose and outcome. The full list "
        "is in Appendix C.")
    r.table("cases", "Representative test cases", ["ID", "Test", "Expected result", "Result"], [
        ["P-05", "Swapped serial dates are repaired", "Only rows matching the swap pattern change, each logged", "Pass"],
        ["P-01", "Wilson interval known value", "9 of 14 gives 38.8% to 83.7% (3 decimals)", "Pass"],
        ["S-03", "Same seed gives identical results; different seed differs", "Bit-identical KPIs for equal seeds", "Pass"],
        ["S-04", "Conservation of devices", "Every stored device is either collected or not", "Pass"],
        ["E-03", "Device conservation and KPI consistency (twin)", "Totals agree across channels and states", "Pass"],
        ["E-05", "More vans give shorter waits (same seed)", "Mean wait decreases with fleet size", "Pass"],
        ["E-06", "No channels means no collection", "All demand recorded as unmet", "Pass"],
        ["E-11", "Common random numbers", "Changing one lever does not reshuffle unaffected households", "Pass"],
        ["E-12", "Real booking is served first", "Injected booking leaves the queue before older simulated ones", "Pass"],
        ["V-03", "Login, roles and sessions", "Each role reaches only its endpoints; sign-out ends the session", "Pass"],
        ["V-04", "Keep-alive connection never leaks identity", "Alternating cookie and no-cookie requests on one connection return admin, public, admin, public", "Pass"],
        ["V-09", "Full lifecycle with record and verification", "Book, assign, collect, wipe, record, verify, manifest succeed", "Pass"],
        ["V-10", "CSV formula injection neutralised", "A note starting with =HYPERLINK is exported with a leading apostrophe", "Pass"],
        ["V-14", "Login rate limit", "The 11th failed login in a row returns HTTP 429", "Pass"],
        ["V-15", "Origin secret", "Without the header a page returns 403; with it, 200", "Pass"],
        ["V-17", "Database from v0.3 upgrades in place", "Migration adds columns and tables without data loss", "Pass"],
    ], widths=[0.55, 2.0, 2.65, 0.7], font=9.3)

    r.h2("6.4 Test Results")
    r.p("All 50 automated tests passed. {t:results} gives the result by suite as reported by the test runners.")
    r.table("results", "Automated test results, 8 December 2026", ["Suite", "Command", "Tests", "Passed", "Failed", "Run time"], [
        ["Survey pipeline", "python -m unittest discover -s tests (poc)", "10", "10", "0", "0.02 s"],
        ["First-version model", "node --test tests/sim.test.js (poc)", "8", "8", "0", "0.28 s"],
        ["Twin engine", "node --test tests/engine.test.js (twin)", "15", "15", "0", "0.40 s"],
        ["Server", "python tests/test_server.py (twin)", "17", "17", "0", "4.90 s"],
        ["Total", "", "50", "50", "0", ""],
    ], widths=[1.3, 2.6, 0.5, 0.55, 0.5, 0.6], font=9.3, align="llrrrr")
    r.p("The deployment smoke test (45 read-only checks, 52 with a write cycle) is part of every cloud update. It was not "
        "re-run against the cloud site for this report, so we do not quote a current result for it.")

    r.h2("6.5 Model Verification")
    r.p("Four properties give confidence that the model computes what it is meant to compute. <b>Conservation:</b> every "
        "stored device ends a run in exactly one place (collected at the door, collected at a centre or still at home), and "
        "the tests check this sum. <b>Determinism:</b> the same seed reproduces every indicator exactly, which makes "
        "results auditable. <b>Monotonicity:</b> adding vans never lengthens the mean wait in the tested configuration, and "
        "removing all channels collects nothing. <b>Isolation of levers:</b> under common random numbers, a lever change "
        "leaves unaffected households' draws unchanged. These are necessary conditions for correctness, not proof of it.")

    r.h2("6.6 Sensitivity Analysis")
    r.p("The sensitivity analysis asks which assumptions matter. The base configuration has 3,000 households, a 30-day "
        "horizon, three optimised centres and doorstep pickup with two vans; each setting is replicated three times. At the "
        "default values the model collects 6,924 devices with 66.4% of households that hold devices taking part and a mean "
        "doorstep wait of 12.6 hours. Each assumption was then set to its low and high value with everything else fixed. "
        "{f:tornado} and {t:sens} show the results, and {f:sensscreen} shows the same analysis as displayed in the twin.")
    r.fig("tornado", "f6_tornado.png", "Sensitivity of devices collected in 30 days to each assumption and to survey "
          "resampling (data: docs/results.json)", 6.2)
    r.table("sens", "One-at-a-time sensitivity of devices collected and mean doorstep wait (base 6,924 devices, 12.6 h)",
            ["Assumption", "Low", "High", "Devices (low)", "Devices (high)", "Wait h (low)", "Wait h (high)"], [
                ["Stated willingness → action (×)", "0.5", "1.5", "3,539", "8,431", "5.8", "22.6"],
                ["Lift per matched motivator", "0.1", "0.4", "6,447", "7,221", "10.1", "13.2"],
                ["Doorstep patience (days)", "1", "7", "6,705", "6,924", "8.8", "12.6"],
                ["Minutes per pickup", "4", "10", "6,924", "6,766", "9.2", "20.5"],
                ["Van speed (km/h)", "12", "25", "6,770", "6,926", "21.4", "7.6"],
                ["Max stops per van trip", "6", "18", "6,808", "6,924", "21.5", "11.9"],
                ["Lift when main barrier removed", "0.25", "0.75", "6,883", "6,941", "12.5", "12.5"],
                ["Household spread around PIN (km)", "0.8", "2", "6,943", "6,896", "10.4", "15.1"],
                ["Road / straight-line factor", "1.15", "1.5", "6,933", "6,892", "9.7", "16.8"],
                ["Travel limit if “prefer doorstep” (km)", "0.25", "1.5", "6,924", "6,924", "12.6", "12.6"],
            ], widths=[2.1, 0.45, 0.45, 0.8, 0.8, 0.65, 0.65], font=9, align="lrrrrrr")
    r.fig("sensscreen", "f6_sens_screen.png", "Sensitivity analysis as shown in the Digital Twin after 83 runs (screenshot)", 6.2)
    r.p("Three findings stand out. First, the conversion from stated willingness to action dominates: scaling it from "
        "×0.5 to ×1.5 moves 30-day collections from 3,539 to 8,431 devices, a swing of 4,892. Second, the "
        "operational parameters (van speed, service time, stops per trip) barely change the number of devices collected in "
        "this configuration, because two vans are enough to clear the queue, but they change waiting time a great deal: a "
        "slow van (12 km/h) raises the mean wait from 12.6 to 21.4 hours. Third, the travel limit for respondents who "
        "prefer the doorstep has no effect here because doorstep pickup is offered; it matters only in scenarios without "
        "it. The lesson for the next phase is clear: measuring how many willing households actually book is worth more than "
        "refining any operational parameter.")

    r.h2("6.7 Survey-Sampling Uncertainty")
    r.p("The survey itself is a source of uncertainty because 76 respondents stand in for thousands of households. To "
        "measure this, the model was re-run on 20 bootstrap resamples of the respondents {c:efron1979}. Devices collected "
        "ranged from 5,627 at the 5th percentile to 7,667 at the 95th (median 6,918), and participation from 60.9% to 68.3%. "
        "This spread of about 2,040 devices is smaller than the conversion assumption's swing but larger than any "
        "operational parameter. In the project synopsis, written when only 14 responses existed, the same analysis gave a "
        "survey spread wider than every assumption; the extra 62 responses have narrowed it, which is the expected effect "
        "of a larger sample. The bootstrap cannot correct the sample's bias towards young respondents; it only measures "
        "random sampling error.")

    r.h2("6.8 Fleet Sizing Experiment")
    r.p("To see how operations respond to demand, the twin was run with one, two and three vans at three levels of the "
        "conversion assumption (×0.5, ×1.0, ×1.5), with 3,000 households over 30 days and three "
        "replications each ({t:fleet}, {f:fleet}).")
    r.table("fleet", "Fleet sizing in the Digital Twin (3,000 households, 30 days, three centres plus doorstep pickup)",
            ["Conversion", "Vans", "Pickups", "Pickups per van-day", "Utilisation", "Mean wait (h)", "Cancelled", "Participation"], [
                ["×0.5", "1", "665", "22.2", "99%", "13.9", "0", "33.7%"],
                ["×0.5", "2", "670", "11.2", "76%", "5.8", "0", "33.9%"],
                ["×0.5", "3", "670", "7.4", "55%", "4.9", "0", "33.9%"],
                ["×1.0", "1", "1,041", "34.7", "99%", "30.0", "243", "56.3%"],
                ["×1.0", "2", "1,288", "21.5", "91%", "12.6", "0", "66.4%"],
                ["×1.0", "3", "1,289", "14.3", "77%", "6.3", "0", "66.4%"],
                ["×1.5", "1", "1,078", "35.9", "99%", "31.8", "544", "62.0%"],
                ["×1.5", "2", "1,544", "25.7", "88%", "22.6", "81", "81.1%"],
                ["×1.5", "3", "1,625", "18.1", "78%", "9.9", "0", "84.5%"],
            ], widths=[0.8, 0.45, 0.7, 0.85, 0.75, 0.75, 0.7, 0.85], font=9, align="lrrrrrrr")
    r.fig("fleet", "f6_fleet.png", "Van utilisation, mean wait and cancellations by fleet size at the default conversion", 6.2)
    r.p("At the default conversion one van is saturated (99% utilisation), households wait 30 hours on average and 243 "
        "requests are cancelled after three days. A second van removes all cancellations and halves the wait; a third adds "
        "only one pickup and lowers utilisation to 77%. Two vans are therefore the efficient fleet for 3,000 households "
        "under these assumptions. The answer changes with conversion: at ×1.5 even two vans leave 81 cancellations. "
        "This is the practical meaning of the sensitivity result, since the fleet a planner should buy depends on a number "
        "only a pilot can measure.")

    r.h2("6.9 Defects Found and Fixed")
    r.p("Testing and use found several defects. Two are worth recording because they shaped the tests. The first was the "
        "locale swap in survey timestamps (Section 3.5), now covered by two pipeline tests. The second appeared after "
        "deployment: the server kept per-request state on a handler object, and because CloudFront reuses connections to "
        "the origin across viewers, a request could in principle see the identity of the previous request on the same "
        "connection. The fix resets all per-request state at the start of each request, and test V-04 now sends an "
        "authenticated and an anonymous request over one connection to prove that identity never carries over.")
    r.p("A smaller defect was found while preparing this report. The explanatory text in the twin's sensitivity dialog "
        "said that the survey bar resamples “the 14 survey responses”, although the chart label and the computation "
        "already used all 76 ({f:sensscreen}). The number had been typed into the page by hand, so it did not follow the "
        "data. It now reads the response count from the survey metadata when the page loads, which keeps the text in step "
        "with any future survey file. The change affected wording only, not results; it was checked in a browser and "
        "released to the live deployment, where all 45 read-only smoke checks passed.")

    r.h2("6.10 Limits of Validation")
    r.p("The model has face validity, in the sense that its behaviour matches what one would expect (more vans shorten "
        "waits, doorstep pickup reaches households that will not travel), and its behavioural inputs come from real answers. "
        "It has not been validated against observed collections, because the service has not yet run in the field. Until "
        "pilot data exist, the outputs should be read as comparisons between scenarios under stated assumptions, not as "
        "predictions of how many devices Jammu will hand over.")
